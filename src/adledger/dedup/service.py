"""Public deduplication operations."""

from adledger.dedup.events import (channel_conversion_counts, channel_index,
                                   conversion_index, conversion_stats,
                                   duplicate_events, event_bounds,
                                   event_credit_profile, event_count,
                                   events_for_channel, events_for_conversion,
                                   revision_events, shard_provenance,
                                   shard_order, unique_events)


def unique(receipts):
    return unique_events(receipts)


def channel(rows, name):
    return events_for_channel(rows, name)


def conversion(rows, identity):
    return events_for_conversion(rows, identity)


def provenance(rows):
    return shard_provenance(rows)


def duplicates(receipts):
    return duplicate_events(receipts)


def conversions(rows):
    return conversion_index(rows)


def channels(rows):
    return channel_index(rows)


def revisions(rows):
    return revision_events(rows)


def bounds(rows):
    return event_bounds(rows)


def conversion_summary(rows):
    return conversion_stats(rows)


def shards(rows):
    return shard_order(rows)


def conversions_by_channel(rows):
    return channel_conversion_counts(rows)


def credit_profile(rows):
    return event_credit_profile(rows)


def count(rows):
    return event_count(rows)
