"""Public attribution credit operations."""

from adledger.credit.credits import (channel_delta, conversion_credits,
                                     credit_balance, credit_manifest,
                                     credit_ranges, channel_credit,
                                     channel_event_density, channel_fraction,
                                     channel_order, compare_conversions,
                                     credit_bands, credit_summary,
                                     conversion_shape,
                                     normalize_shares, per_conversion_total,
                                     rebased_credit, shares, summarize,
                                     top_channels)


def total(rows, channels):
    return summarize(rows, channels)


def share(record):
    return shares(record)


def conversions(rows, identities, channels):
    return conversion_credits(rows, identities, channels)


def difference(before, after):
    return channel_delta(before, after)


def manifest(record):
    return credit_manifest(record)


def normalized(record):
    return normalize_shares(record)


def ranges(record):
    return credit_ranges(record)


def top(record, limit):
    return top_channels(record, limit)


def balance(before, after):
    return credit_balance(before, after)


def channel(record, name):
    return channel_credit(record, name)


def overview(record):
    return credit_summary(record)


def conversion_shape(rows, channels):
    return conversion_shape(rows, channels)


def conversion_totals(rows):
    return per_conversion_total(rows)


def order(record):
    return channel_order(record)


def fraction(record, name):
    return channel_fraction(record, name)


def bands(record):
    return credit_bands(record)


def rebase(record, new_total):
    return rebased_credit(record, new_total)


def conversion_compare(before, after):
    return compare_conversions(before, after)


def density(rows, channels):
    return channel_event_density(rows, channels)
