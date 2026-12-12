"""Public budget allocation operations."""

from adledger.budget.allocate import (allocation_difference, allocation_range,
                                      allocation_shares, allocate,
                                      budget_remaining, issue,
                                      pending_summary,
                                      pending_channels, allocation_total,
                                      scope_balance as _scope_balance,
                                      summary, top_allocations,
                                      validate_voucher, voucher_chain,
                                      voucher_inventory, zero_channels)
from adledger.policy import LATE_SHARD_POLICY, scope_for as _scope_for


def split(budget, credits):
    return allocate(budget, credits)


def release(snapshot, config, request, supersedes=None):
    return issue(snapshot, config, request, supersedes)


def policy():
    return LATE_SHARD_POLICY


def scope(snapshot):
    return _scope_for(snapshot["coverage"])


def envelope(record):
    return allocation_range(record["allocations"])


def validate(record):
    return validate_voucher(record)


def describe(record):
    return summary(record)


def difference(before, after):
    return allocation_difference(before, after)


def shares(record):
    return allocation_shares(record)


def pending(record):
    return pending_summary(record)


def history(records):
    return voucher_chain(records)


def pending_channels_for(record):
    return pending_channels(record)


def total(record):
    return allocation_total(record)


def inventory(record):
    return voucher_inventory(record)


def zero(record):
    return zero_channels(record)


def top(record, limit):
    return top_allocations(record, limit)


def scope_balance(record):
    return _scope_balance(record)


def remaining(record):
    return budget_remaining(record)
