"""Build current attribution evidence from latest shards."""

from adledger.coverage.service import audit as coverage_audit
from adledger.credit.service import total as credit_total
from adledger.dedup.service import provenance, unique
from adledger.snapshot.contracts import AttributionSnapshot


def latest_receipts(receipts):
    selected = {}
    for receipt in receipts:
        current = selected.get(receipt["shard"])
        if current is None or receipt["generation"] > current["generation"]:
            selected[receipt["shard"]] = receipt
    return list(selected.values())


def build_snapshot(config, receipts):
    current = latest_receipts(receipts)
    events = unique(current)
    snapshot = AttributionSnapshot(
        campaign=config["campaign"],
        cycle=config["cycle"],
        credits=credit_total(events, config["channels"]),
        coverage=coverage_audit(config, current),
        provenance=provenance(events),
    )
    return snapshot.as_record()


def summarize(record):
    snapshot = AttributionSnapshot.from_record(record)
    return {
        "campaign": snapshot.campaign,
        "cycle": snapshot.cycle,
        "credits": snapshot.credits,
        "ready": snapshot.coverage["ready"],
        "missing": snapshot.coverage["missing"],
        "shards": sorted(snapshot.coverage["shards"]),
    }


def difference(before, after):
    old = AttributionSnapshot.from_record(before)
    new = AttributionSnapshot.from_record(after)
    if old.campaign != new.campaign or old.cycle != new.cycle:
        raise ValueError("snapshot comparison requires one campaign cycle")
    return {
        "credits": {
            channel: new.credits["channels"].get(channel, 0)
            - old.credits["channels"].get(channel, 0)
            for channel in sorted(
                old.credits["channels"].keys()
                | new.credits["channels"].keys())
        },
        "missing_before": list(old.coverage["missing"]),
        "missing_after": list(new.coverage["missing"]),
    }


def audit_snapshot(record, config):
    snapshot = AttributionSnapshot.from_record(record)
    if snapshot.campaign != config["campaign"]:
        raise ValueError("snapshot campaign does not match the plan")
    if snapshot.cycle != config["cycle"]:
        raise ValueError("snapshot cycle does not match the plan")
    channel_set = set(snapshot.credits["channels"])
    if channel_set != set(config["channels"]):
        raise ValueError("snapshot channel set does not match the plan")
    if snapshot.credits["total"] != sum(
            snapshot.credits["channels"].values()):
        raise ValueError("snapshot credit total is inconsistent")
    return {
        "campaign": snapshot.campaign,
        "cycle": snapshot.cycle,
        "ready": snapshot.coverage["ready"],
        "channels": len(channel_set),
        "shards": len(snapshot.coverage["shards"]),
        "total": snapshot.credits["total"],
    }


def provenance_summary(record):
    snapshot = AttributionSnapshot.from_record(record)
    return {
        "shards": {
            key: {
                "events": value["events"],
                "conversions": len(value["conversions"]),
            }
            for key, value in sorted(snapshot.provenance.items())
        },
        "events": sum(value["events"] for value in snapshot.provenance.values()),
    }


def revision_map(record):
    snapshot = AttributionSnapshot.from_record(record)
    return {
        shard: row["generation"]
        for shard, row in snapshot.coverage["shards"].items()
    }


def digest_parts(record):
    snapshot = AttributionSnapshot.from_record(record)
    return {
        "campaign": snapshot.campaign,
        "cycle": snapshot.cycle,
        "credit_channels": sorted(snapshot.credits["channels"]),
        "ready": snapshot.coverage["ready"],
        "missing": list(snapshot.coverage["missing"]),
        "provenance": sorted(snapshot.provenance),
    }


def pending_credit(record):
    snapshot = AttributionSnapshot.from_record(record)
    if snapshot.coverage["ready"]:
        return 0
    return snapshot.credits["total"]


def credit_order(record):
    snapshot = AttributionSnapshot.from_record(record)
    return tuple(
        channel for channel, credit in sorted(
            snapshot.credits["channels"].items(),
            key=lambda row: (-row[1], row[0])))


def snapshot_state(record):
    snapshot = AttributionSnapshot.from_record(record)
    return {
        "campaign": snapshot.campaign,
        "cycle": snapshot.cycle,
        "ready": snapshot.coverage["ready"],
        "missing": list(snapshot.coverage["missing"]),
        "credit_total": snapshot.credits["total"],
    }


def channel_lookup(record, channel):
    snapshot = AttributionSnapshot.from_record(record)
    if channel not in snapshot.credits["channels"]:
        raise ValueError("snapshot does not contain the requested channel")
    return snapshot.credits["channels"][channel]


def snapshot_inventory(record):
    snapshot = AttributionSnapshot.from_record(record)
    return {
        "digest": record["digest"],
        "campaign": snapshot.campaign,
        "cycle": snapshot.cycle,
        "credit_total": snapshot.credits["total"],
        "missing": list(snapshot.coverage["missing"]),
        "provenance": len(snapshot.provenance),
    }


def snapshot_channels(record):
    snapshot = AttributionSnapshot.from_record(record)
    return tuple(sorted(snapshot.credits["channels"]))


def completed_shards(record):
    snapshot = AttributionSnapshot.from_record(record)
    return tuple(sorted(
        shard for shard, row in snapshot.coverage["shards"].items()
        if row["observed"]))


def pending_shards(record):
    snapshot = AttributionSnapshot.from_record(record)
    return tuple(snapshot.coverage["missing"])


def credit_balance(record):
    snapshot = AttributionSnapshot.from_record(record)
    values = snapshot.credits["channels"]
    return {
        "minimum": min(values.values()),
        "maximum": max(values.values()),
        "total": sum(values.values()),
    }
