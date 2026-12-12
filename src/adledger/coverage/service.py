"""Public shard coverage operations."""

from adledger.coverage.shards import (completeness_score, coverage_delta,
                                      coverage_by_generation, coverage_fraction,
                                      coverage_matrix, generation_consistency,
                                      generation_map, incomplete, inspect,
                                      lagging_shards, missing_events,
                                      pending_event_counts, readiness_timeline,
                                      ready_shards, snapshot_scope,
                                      require_shards)


def audit(config, receipts):
    return inspect(config, receipts)


def missing(report):
    return incomplete(report)


def generations(report):
    return generation_map(report)


def difference(before, after):
    return coverage_delta(before, after)


def fraction(report):
    return coverage_fraction(report)


def missing_events_list(report):
    return missing_events(report)


def timeline(config, reports):
    return readiness_timeline(config, reports)


def require(report, shards):
    return require_shards(report, shards)


def matrix(config, receipts):
    return coverage_matrix(config, receipts)


def ready(report):
    return ready_shards(report)


def lagging(report):
    return lagging_shards(report)


def score(report):
    return completeness_score(report)


def generation_audit(report):
    return generation_consistency(report)


def pending_counts(report):
    return pending_event_counts(report)


def by_generation(report):
    return coverage_by_generation(report)


def scope(report):
    return snapshot_scope(report)
