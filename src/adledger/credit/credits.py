"""Exact channel credit totals."""

from adledger.credit.contracts import CreditSummary


def summarize(rows, channels):
    values = dict.fromkeys(channels, 0)
    for row in rows:
        values[row.channel] += row.credit
    return CreditSummary(sum(values.values()), values).as_record()


def shares(record):
    total = record["total"]
    return {
        channel: {
            "credit": credit,
            "share_bps": credit * 10000 // total if total else 0,
        }
        for channel, credit in record["channels"].items()
    }


def conversion_credits(rows, conversions, channels):
    result = {}
    for conversion in conversions:
        selected = [row for row in rows if row.conversion == conversion]
        result[str(conversion)] = summarize(selected, channels)
    return result


def channel_delta(before, after):
    return {
        channel: after["channels"].get(channel, 0)
        - before["channels"].get(channel, 0)
        for channel in sorted(
            before["channels"].keys() | after["channels"].keys())
    }


def credit_manifest(record):
    return {
        "total": record["total"],
        "channels": sorted(record["channels"]),
        "nonzero": sorted(
            channel for channel, credit in record["channels"].items()
            if credit),
    }


def normalize_shares(record):
    total = record["total"]
    if total <= 0:
        raise ValueError("share normalization requires positive credit")
    return {
        channel: credit * 1000000 // total
        for channel, credit in record["channels"].items()
    }


def credit_ranges(record):
    values = record["channels"]
    return {
        "minimum": min(values.values()),
        "maximum": max(values.values()),
        "total": record["total"],
        "channels": len(values),
    }


def top_channels(record, limit):
    if type(limit) is not int or limit <= 0:
        raise ValueError("channel limit must be positive")
    return sorted(
        record["channels"].items(),
        key=lambda row: (-row[1], row[0]))[:limit]


def credit_balance(before, after):
    delta = channel_delta(before, after)
    return {
        "delta": delta,
        "total_delta": sum(delta.values()),
        "changed": sorted(channel for channel, value in delta.items() if value),
    }


def channel_credit(record, channel):
    return record["channels"].get(channel, 0)


def credit_summary(record):
    return {
        "total": record["total"],
        "channels": len(record["channels"]),
        "positive": len([value for value in record["channels"].values() if value]),
        "zero": len([value for value in record["channels"].values() if not value]),
    }


def conversion_shape(rows, channels):
    conversions = sorted({row.conversion for row in rows})
    return [
        {
            "conversion": conversion,
            "channels": len({row.channel for row in rows
                             if row.conversion == conversion}),
        }
        for conversion in conversions
    ]


def per_conversion_total(rows):
    result = {}
    for row in rows:
        result[str(row.conversion)] = result.get(str(row.conversion), 0) + row.credit
    return dict(sorted(result.items()))


def channel_order(record):
    return tuple(
        channel for channel, credit in sorted(
            record["channels"].items(), key=lambda row: (-row[1], row[0])))


def channel_fraction(record, channel):
    total = record["total"]
    if total <= 0:
        return 0
    return record["channels"].get(channel, 0) * 1000000 // total


def credit_bands(record):
    return {
        channel: {
            "credit": credit,
            "zero": credit == 0,
        }
        for channel, credit in sorted(record["channels"].items())
    }


def rebased_credit(record, new_total):
    if type(new_total) is not int or new_total <= 0:
        raise ValueError("new total must be positive")
    total = record["total"]
    if total <= 0:
        raise ValueError("cannot rebase empty credit")
    return {
        channel: credit * new_total // total
        for channel, credit in record["channels"].items()
    }


def compare_conversions(before, after):
    return {
        conversion: {
            "before": before.get(conversion, 0),
            "after": after.get(conversion, 0),
            "delta": after.get(conversion, 0) - before.get(conversion, 0),
        }
        for conversion in sorted(before.keys() | after.keys())
    }


def channel_event_density(rows, channels):
    counts = dict.fromkeys(channels, 0)
    for row in rows:
        counts[row.channel] += 1
    return counts
