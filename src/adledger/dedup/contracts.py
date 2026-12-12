"""Unique attribution event records."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AttributionEvent:
    event: int
    conversion: int
    channel: str
    credit: int
    shard: str
    generation: int

    def as_record(self):
        return {
            "event": self.event,
            "conversion": self.conversion,
            "channel": self.channel,
            "credit": self.credit,
            "shard": self.shard,
            "generation": self.generation,
        }
