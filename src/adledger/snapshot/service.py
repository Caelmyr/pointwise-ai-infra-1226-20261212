"""Public attribution snapshot operations."""

from adledger.snapshot.builder import (audit_snapshot, build_snapshot,
                                       channel_lookup, completed_shards,
                                       credit_balance as _credit_balance,
                                       credit_order,
                                       difference, digest_parts,
                                       pending_credit,
                                       pending_shards as _pending_shards,
                                       provenance_summary, revision_map,
                                       snapshot_channels, snapshot_inventory,
                                       snapshot_state, summarize)
from adledger.snapshot.contracts import AttributionSnapshot


def build(config, receipts):
    return build_snapshot(config, receipts)


def summary(record):
    return summarize(record)


def compare(before, after):
    return difference(before, after)


def load(record):
    return AttributionSnapshot.from_record(record)


def audit(record, config):
    return audit_snapshot(record, config)


def provenance(record):
    return provenance_summary(record)


def revisions(record):
    return revision_map(record)


def parts(record):
    return digest_parts(record)


def pending(record):
    return pending_credit(record)


def order(record):
    return credit_order(record)


def state(record):
    return snapshot_state(record)


def channel(record, name):
    return channel_lookup(record, name)


def inventory(record):
    return snapshot_inventory(record)


def channels(record):
    return snapshot_channels(record)


def completed(record):
    return completed_shards(record)


def pending_shards(record):
    return _pending_shards(record)


def credit_balance(record):
    return _credit_balance(record)
