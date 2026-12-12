"""Check which required attribution shards were received."""

from adledger.coverage.contracts import ShardCoverage


def inspect(config, receipts):
    by_shard = {}
    for receipt in receipts:
        current = by_shard.get(receipt["shard"])
        if current is None or receipt["generation"] > current["generation"]:
            by_shard[receipt["shard"]] = receipt
    report = {}
    for shard in config["required_shards"]:
        receipt = by_shard.get(shard)
        report[shard] = ShardCoverage(
            shard, receipt is not None,
            None if receipt is None else receipt["generation"],
            0 if receipt is None else len(receipt["events"])).as_record()
    missing = tuple(sorted(shard for shard, row in report.items()
                           if not row["observed"]))
    return {"ready": not missing, "missing": missing, "shards": report}


def incomplete(report):
    return tuple(report["missing"])


def generation_map(report):
    return {
        shard: row["generation"]
        for shard, row in report["shards"].items()
    }


def coverage_delta(before, after):
    return {
        shard: {
            "before": before["shards"].get(shard, {"observed": False}),
            "after": after["shards"].get(shard, {"observed": False}),
        }
        for shard in sorted(
            before["shards"].keys() | after["shards"].keys())
        if before["shards"].get(shard) != after["shards"].get(shard)
    }


def coverage_fraction(report):
    total = len(report["shards"])
    observed = sum(1 for row in report["shards"].values() if row["observed"])
    return {
        "observed": observed,
        "total": total,
        "fraction_bps": observed * 10000 // total if total else 0,
    }


def missing_events(report):
    return tuple(sorted(
        shard for shard, row in report["shards"].items()
        if not row["observed"]))


def readiness_timeline(config, reports):
    timeline = []
    for report in reports:
        timeline.append({
            "ready": report["ready"],
            "observed": len(config["required_shards"]) - len(report["missing"]),
            "missing": list(report["missing"]),
        })
    return timeline


def require_shards(report, shards):
    selected = tuple(sorted(set(shards)))
    missing = tuple(shard for shard in selected if shard in report["missing"])
    return {"selected": selected, "ready": not missing, "missing": missing}


def coverage_matrix(config, receipts):
    report = inspect(config, receipts)
    return {
        shard: {
            "observed": row["observed"],
            "generation": row["generation"],
            "events": row["events"],
        }
        for shard, row in report["shards"].items()
    }


def ready_shards(report):
    return tuple(sorted(
        shard for shard, row in report["shards"].items() if row["observed"]))


def lagging_shards(report):
    return tuple(sorted(report["missing"]))


def completeness_score(report):
    total = len(report["shards"])
    ready = total - len(report["missing"])
    return {"ready": ready, "total": total,
            "score_bps": ready * 10000 // total if total else 0}


def generation_consistency(report):
    generations = [
        row["generation"] for row in report["shards"].values()
        if row["generation"] is not None]
    return {
        "generations": sorted(set(generations)),
        "uniform": len(set(generations)) <= 1,
    }


def pending_event_counts(report):
    return {
        shard: 0
        for shard in report["missing"]
    }


def coverage_by_generation(report):
    result = {}
    for shard, row in report["shards"].items():
        generation = row["generation"]
        if generation is None:
            continue
        result.setdefault(generation, []).append(shard)
    return {
        generation: sorted(shards)
        for generation, shards in sorted(result.items())
    }


def snapshot_scope(report):
    return {
        "ready": report["ready"],
        "missing": list(report["missing"]),
        "observed": sorted(
            shard for shard, row in report["shards"].items()
            if row["observed"]),
    }
