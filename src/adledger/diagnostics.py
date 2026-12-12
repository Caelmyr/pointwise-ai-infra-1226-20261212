"""Attribution demos and stress probes."""

import random
from pathlib import Path
from statistics import quantiles
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from adledger.intake.service import receive
from adledger.snapshot.service import build
from adledger.workbench import Workbench


def config_record():
    return {
        "campaign": "summer",
        "cycle": "c1",
        "budget": 100000,
        "channels": ["search", "social", "display"],
        "required_shards": ["click", "view", "exchange"],
    }


def events():
    return {
        "click": [
            {"event": 1, "conversion": 101, "channel": "search", "credit": 4000},
            {"event": 2, "conversion": 101, "channel": "social", "credit": 6000},
            {"event": 3, "conversion": 102, "channel": "search", "credit": 5000},
        ],
        "view": [
            {"event": 4, "conversion": 102, "channel": "display", "credit": 5000},
        ],
        "exchange": [
            {"event": 5, "conversion": 103, "channel": "social", "credit": 7000},
            {"event": 6, "conversion": 103, "channel": "display", "credit": 3000},
        ],
    }


def receipt(shard, generation=1):
    return {
        "campaign": "summer",
        "cycle": "c1",
        "shard": shard,
        "generation": generation,
        "chunks": [events()[shard]],
    }


def demo(workbench):
    def send(action, **data):
        return workbench.execute(action, data)["result"]

    send("configure", config=config_record())

    # exchange is late: click/view evidence is published first as a
    # provisional deadline voucher covering the full campaign budget.
    for shard in ("click", "view"):
        send("upload", receipt=receipt(shard))
    partial = send("snapshot")
    provisional = send(
        "release", request="deadline-c1", snapshot=partial["digest"])
    restarted = Workbench(workbench.ledger.storage.path)
    provisional_after_restart = restarted.execute("active", {})

    # The late exchange shard arrives; rebuilt evidence funds a complete
    # voucher that supersedes the provisional one.
    send("upload", receipt=receipt("exchange"))
    complete = send("snapshot")
    settled = send(
        "release", request="settle-c1", snapshot=complete["digest"])
    settled_restart = Workbench(workbench.ledger.storage.path)
    return {
        "policy": provisional["policy"],
        "partial_evidence": partial,
        "provisional": provisional,
        "restart_provisional": provisional_after_restart,
        "complete_evidence": complete,
        "settled": settled,
        "restart_active": settled_restart.execute("active", {}),
        "status": workbench.execute("status", {}),
        "integrity": workbench.execute("integrity", {}),
    }


def isolated_demo():
    with TemporaryDirectory() as directory:
        return demo(Workbench(Path(directory) / "adledger.db"))


def synthetic_receipt(shard, count, credit, offset):
    rows = [
        {"event": offset + index,
         "conversion": 1000 + offset + index // 2,
         "channel": "search" if index % 2 == 0 else "social",
         "credit": credit}
        for index in range(count)
    ]
    return {
        "campaign": "summer", "cycle": "c1", "shard": shard,
        "generation": 1, "chunks": [rows],
    }


def fuzz(size, rounds, seed):
    config = config_record()
    rng = random.Random(seed)
    baseline = None
    for _ in range(rounds):
        receipts = []
        cursor = 0
        for shard in config["required_shards"]:
            raw = synthetic_receipt(shard, size, 10, cursor)
            rows = list(raw["chunks"][0])
            rng.shuffle(rows)
            chunks = []
            while rows:
                width = rng.randrange(1, 23)
                chunks.append(rows[:width])
                rows = rows[width:]
            raw["chunks"] = chunks
            receipts.append(receive(raw, config))
            cursor += size
        # Shard arrival order must not change the sealed evidence either.
        rng.shuffle(receipts)
        record = build(config, receipts)
        reversed_record = build(config, list(reversed(receipts)))
        if reversed_record["digest"] != record["digest"]:
            raise ValueError("shard arrival order changed the snapshot digest")
        if baseline is None:
            baseline = record["credits"]
        if record["credits"] != baseline:
            raise ValueError("chunk grouping changed attribution credits")
    return {"trials": rounds, "size": size, "seed": seed,
            "total_credit": baseline["total"],
            "invariant": "arrival order and chunking never change credit"}


def bench(size, repeats):
    config = config_record()
    timings = []
    tracemalloc.start()
    try:
        for _ in range(repeats):
            started = perf_counter()
            receipts = [
                receive(synthetic_receipt(shard, size, 10, index * size),
                        config)
                for index, shard in enumerate(config["required_shards"])
            ]
            build(config, receipts)
            timings.append(perf_counter() - started)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return {
        "shards": 3,
        "events_per_shard": size,
        "repeats": repeats,
        "snapshots_per_second": repeats / sum(timings),
        "p95_seconds": quantiles(timings, n=20, method="inclusive")[18],
        "peak_bytes": peak,
    }
