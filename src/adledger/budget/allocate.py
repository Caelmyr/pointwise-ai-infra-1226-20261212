"""Allocate an exact integer campaign budget by attribution credit."""

from adledger.budget.contracts import BudgetVoucher
from adledger.intake.contracts import digest, key
from adledger.policy import LATE_SHARD_POLICY, scope_for


def allocate(budget, credits):
    total = sum(credits.values())
    if total <= 0:
        raise ValueError("budget allocation requires positive attribution credit")
    floors = {
        channel: budget * credit // total
        for channel, credit in credits.items()
    }
    remainders = {
        channel: (budget * credit) % total
        for channel, credit in credits.items()
    }
    left = budget - sum(floors.values())
    order = sorted(
        credits, key=lambda channel: (-remainders[channel], channel))
    for channel in order[:left]:
        floors[channel] += 1
    return floors


def allocation_range(allocations):
    """Public budget envelope: every channel amount and the conserved total."""
    amounts = list(allocations.values())
    if not amounts:
        raise ValueError("allocation range requires at least one channel")
    return {
        "min": min(amounts),
        "max": max(amounts),
        "total": sum(amounts),
    }


def issue(snapshot, config, request, supersedes=None):
    """Publish the single deadline-voucher policy against an evidence snapshot."""
    pending = tuple(snapshot["coverage"]["missing"])
    scope = scope_for(snapshot["coverage"])
    allocations = allocate(config["budget"], snapshot["credits"]["channels"])
    ticket = "BV-" + digest({
        "policy": LATE_SHARD_POLICY,
        "request": request,
        "snapshot": snapshot["digest"],
        "allocations": allocations,
    })[:16]
    return BudgetVoucher(
        ticket=ticket,
        request=key(request, "request"),
        campaign=config["campaign"],
        cycle=config["cycle"],
        snapshot=snapshot["digest"],
        budget=config["budget"],
        allocations=allocations,
        pending_shards=pending,
        scope=scope,
        supersedes=supersedes,
    ).as_record()


def validate_voucher(record):
    voucher = BudgetVoucher.from_record(record)
    if voucher.budget != sum(voucher.allocations.values()):
        raise ValueError("budget voucher does not conserve the campaign budget")
    return record


def summary(record):
    voucher = BudgetVoucher.from_record(record)
    return {
        "ticket": voucher.ticket,
        "snapshot": voucher.snapshot,
        "budget": voucher.budget,
        "allocations": voucher.allocations,
        "pending_shards": list(voucher.pending_shards),
        "scope": voucher.scope,
        "supersedes": voucher.supersedes,
    }


def allocation_difference(before, after):
    return {
        channel: after["allocations"].get(channel, 0)
        - before["allocations"].get(channel, 0)
        for channel in sorted(
            before["allocations"].keys() | after["allocations"].keys())
    }


def allocation_shares(record):
    voucher = BudgetVoucher.from_record(record)
    return {
        channel: {
            "amount": amount,
            "share_bps": amount * 10000 // voucher.budget,
        }
        for channel, amount in sorted(voucher.allocations.items())
    }


def pending_summary(record):
    voucher = BudgetVoucher.from_record(record)
    return {
        "scope": voucher.scope,
        "pending": list(voucher.pending_shards),
        "provisional": voucher.scope == "provisional",
        "budget": voucher.budget,
    }


def voucher_chain(records):
    by_digest = {record["digest"]: record for record in records}
    for record in records:
        if record["supersedes"] and record["supersedes"] not in by_digest:
            raise ValueError("budget voucher history has a missing predecessor")
    latest = [
        record for record in records
        if not any(other["supersedes"] == record["digest"]
                   for other in records)
    ]
    return {"latest": sorted(row["digest"] for row in latest),
            "count": len(records)}


def pending_channels(record):
    voucher = BudgetVoucher.from_record(record)
    return tuple(sorted(voucher.allocations)) if voucher.pending_shards else ()


def allocation_total(record):
    voucher = BudgetVoucher.from_record(record)
    return sum(voucher.allocations.values())


def voucher_inventory(record):
    voucher = BudgetVoucher.from_record(record)
    return {
        "ticket": voucher.ticket,
        "campaign": voucher.campaign,
        "cycle": voucher.cycle,
        "budget": voucher.budget,
        "scope": voucher.scope,
        "pending": list(voucher.pending_shards),
    }


def zero_channels(record):
    voucher = BudgetVoucher.from_record(record)
    return tuple(channel for channel, amount in voucher.allocations.items()
                 if amount == 0)


def top_allocations(record, limit):
    if type(limit) is not int or limit <= 0:
        raise ValueError("allocation limit must be positive")
    voucher = BudgetVoucher.from_record(record)
    return tuple(sorted(
        voucher.allocations.items(),
        key=lambda row: (-row[1], row[0]))[:limit])


def scope_balance(record):
    voucher = BudgetVoucher.from_record(record)
    return {
        "provisional": voucher.scope == "provisional",
        "pending": len(voucher.pending_shards),
        "allocated": sum(voucher.allocations.values()),
    }


def budget_remaining(record):
    voucher = BudgetVoucher.from_record(record)
    return voucher.budget - sum(voucher.allocations.values())
