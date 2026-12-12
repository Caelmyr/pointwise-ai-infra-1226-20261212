"""Deduplicate event identities across attribution shards."""

from adledger.dedup.contracts import AttributionEvent


def unique_events(receipts):
    events = {}
    for receipt in receipts:
        for row in receipt["events"]:
            event = AttributionEvent(
                row["event"], row["conversion"], row["channel"],
                row["credit"], receipt["shard"], receipt["generation"])
            prior = events.get(event.event)
            if (prior is not None
                    and (prior.conversion, prior.channel, prior.credit)
                    != (event.conversion, event.channel, event.credit)):
                raise ValueError("attribution event conflict across shards")
            events[event.event] = event
    return tuple(events[event] for event in sorted(events))


def events_for_channel(rows, channel):
    return tuple(row for row in rows if row.channel == channel)


def events_for_conversion(rows, conversion):
    return tuple(row for row in rows if row.conversion == conversion)


def shard_provenance(rows):
    result = {}
    for row in rows:
        key = f"{row.shard}:{row.generation}"
        item = result.setdefault(key, {
            "shard": row.shard,
            "generation": row.generation,
            "events": 0,
            "conversions": set(),
        })
        item["events"] += 1
        item["conversions"].add(row.conversion)
    return {
        key: {**value, "conversions": sorted(value["conversions"])}
        for key, value in sorted(result.items())
    }


def duplicate_events(receipts):
    seen = {}
    duplicates = []
    for receipt in receipts:
        for row in receipt["events"]:
            prior = seen.get(row["event"])
            if prior is not None:
                duplicates.append(row["event"])
            seen[row["event"]] = row
    return tuple(sorted(set(duplicates)))


def conversion_index(rows):
    result = {}
    for row in rows:
        item = result.setdefault(str(row.conversion), {
            "channels": set(),
            "events": 0,
            "credit": 0,
        })
        item["channels"].add(row.channel)
        item["events"] += 1
        item["credit"] += row.credit
    return {
        conversion: {
            **value,
            "channels": sorted(value["channels"]),
        }
        for conversion, value in sorted(result.items())
    }


def channel_index(rows):
    result = {}
    for row in rows:
        item = result.setdefault(row.channel, {
            "events": 0, "conversions": set(), "credit": 0})
        item["events"] += 1
        item["conversions"].add(row.conversion)
        item["credit"] += row.credit
    return {
        channel: {**value, "conversions": sorted(value["conversions"])}
        for channel, value in sorted(result.items())
    }


def revision_events(rows):
    result = {}
    for row in rows:
        key = f"{row.shard}:{row.generation}"
        result[key] = result.get(key, 0) + 1
    return dict(sorted(result.items()))


def event_bounds(rows):
    if not rows:
        raise ValueError("event bounds require at least one event")
    return {"minimum": min(row.event for row in rows),
            "maximum": max(row.event for row in rows)}


def conversion_stats(rows):
    index = conversion_index(rows)
    return {
        "conversions": len(index),
        "events": sum(row["events"] for row in index.values()),
        "multi_touch": sum(1 for row in index.values() if len(row["channels"]) > 1),
    }


def shard_order(rows):
    return tuple(sorted({f"{row.shard}:{row.generation}" for row in rows}))


def channel_conversion_counts(rows):
    result = {}
    for row in rows:
        item = result.setdefault(row.channel, set())
        item.add(row.conversion)
    return {channel: len(values) for channel, values in sorted(result.items())}


def event_credit_profile(rows):
    if not rows:
        raise ValueError("credit profile requires events")
    values = [row.credit for row in rows]
    return {"total": sum(values), "minimum": min(values),
            "maximum": max(values), "events": len(values)}


def event_count(rows):
    return len(rows)
