"""Public attribution intake operations."""

from adledger.intake.normalize import (normalize_config, normalize_receipt,
                                      receipt_delta, receipt_inventory,
                                      receipt_event_count, receipt_event_ids,
                                      receipt_key,
                                      receipt_summary)


def configure(raw):
    return normalize_config(raw)


def receive(raw, config):
    return normalize_receipt(raw, config)


def record_key(receipt):
    return receipt_key(receipt)


def summarize(receipt):
    return receipt_summary(receipt)


def inventory(receipts, config):
    return receipt_inventory(receipts, config)


def delta(previous, current):
    return receipt_delta(previous, current)


def event_ids(receipt):
    return receipt_event_ids(receipt)


def event_count(receipt):
    return receipt_event_count(receipt)
