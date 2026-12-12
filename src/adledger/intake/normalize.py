"""Normalize campaign plans and attribution shard receipts."""

from adledger.intake.contracts import digest, integer, key, object_fields


def normalize_config(raw):
    object_fields(raw, {"campaign", "cycle", "budget", "channels",
                        "required_shards"})
    channels = raw["channels"]
    if not isinstance(channels, list) or not 1 <= len(channels) <= 32:
        raise ValueError("channels must contain one to 32 names")
    normalized_channels = [key(value, "channel") for value in channels]
    if len(set(normalized_channels)) != len(normalized_channels):
        raise ValueError("channels must be unique")
    shards = raw["required_shards"]
    if not isinstance(shards, list) or not 1 <= len(shards) <= 32:
        raise ValueError("required_shards must contain one to 32 names")
    normalized_shards = [key(value, "shard") for value in shards]
    if len(set(normalized_shards)) != len(normalized_shards):
        raise ValueError("required shards must be unique")
    return {
        "campaign": key(raw["campaign"], "campaign"),
        "cycle": key(raw["cycle"], "cycle"),
        "budget": integer(raw["budget"], "budget", 1, 10**12),
        "channels": sorted(normalized_channels),
        "required_shards": sorted(normalized_shards),
    }


def normalize_event(raw, channels):
    object_fields(raw, {"event", "conversion", "channel", "credit"})
    channel = key(raw["channel"], "channel")
    if channel not in channels:
        raise ValueError("event names an undeclared attribution channel")
    return {
        "event": integer(raw["event"], "event", 0, 2**53 - 1),
        "conversion": integer(raw["conversion"], "conversion", 0, 2**53 - 1),
        "channel": channel,
        "credit": integer(raw["credit"], "credit", 0, 10**12),
    }


def normalize_receipt(raw, config):
    object_fields(raw, {"campaign", "cycle", "shard", "generation", "chunks"})
    if key(raw["campaign"], "campaign") != config["campaign"]:
        raise ValueError("receipt belongs to another campaign")
    if key(raw["cycle"], "cycle") != config["cycle"]:
        raise ValueError("receipt belongs to another attribution cycle")
    shard = key(raw["shard"], "shard")
    if shard not in config["required_shards"]:
        raise ValueError("receipt names an undeclared shard")
    chunks = raw["chunks"]
    if not isinstance(chunks, list) or not 1 <= len(chunks) <= 32768:
        raise ValueError("chunks must contain one to 32768 arrays")
    events = {}
    for chunk in chunks:
        if not isinstance(chunk, list) or len(chunk) > 32768:
            raise ValueError("each chunk must be an array")
        for value in chunk:
            event = normalize_event(value, config["channels"])
            prior = events.get(event["event"])
            if prior is not None and prior != event:
                raise ValueError("one event id carries conflicting attribution")
            events[event["event"]] = event
    if not events:
        raise ValueError("attribution shard contains no events")
    content = {
        "campaign": config["campaign"],
        "cycle": config["cycle"],
        "shard": shard,
        "generation": integer(raw["generation"], "generation", 1, 2**53 - 1),
        "events": [events[event] for event in sorted(events)],
    }
    return {**content, "digest": digest(content)}


def receipt_key(receipt):
    return f"{receipt['shard']}:{receipt['generation']}"


def receipt_summary(receipt):
    credits = [row["credit"] for row in receipt["events"]]
    channels = {}
    for row in receipt["events"]:
        channels[row["channel"]] = channels.get(row["channel"], 0) + row["credit"]
    return {
        "shard": receipt["shard"],
        "generation": receipt["generation"],
        "digest": receipt["digest"],
        "events": len(receipt["events"]),
        "conversions": len({row["conversion"] for row in receipt["events"]}),
        "credit": sum(credits),
        "minimum_credit": min(credits),
        "maximum_credit": max(credits),
        "channels": dict(sorted(channels.items())),
    }


def receipt_inventory(receipts, config):
    inventory = {
        shard: {"generations": [], "latest": None}
        for shard in config["required_shards"]
    }
    for receipt in receipts:
        item = inventory[receipt["shard"]]
        item["generations"].append(receipt["generation"])
        if item["latest"] is None or receipt["generation"] > item["latest"]["generation"]:
            item["latest"] = {
                "generation": receipt["generation"],
                "digest": receipt["digest"],
                "events": len(receipt["events"]),
            }
    for item in inventory.values():
        item["generations"].sort()
    return inventory


def receipt_delta(previous, current):
    if previous["shard"] != current["shard"]:
        raise ValueError("receipt delta requires one shard")
    old = {row["event"]: row for row in previous["events"]}
    new = {row["event"]: row for row in current["events"]}
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(
            event for event in old.keys() & new.keys()
            if old[event] != new[event]),
    }


def receipt_event_ids(receipt):
    return tuple(row["event"] for row in receipt["events"])


def receipt_event_count(receipt):
    return len(receipt["events"])
