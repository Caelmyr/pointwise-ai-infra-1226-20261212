"""Shard coverage record."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ShardCoverage:
    shard: str
    observed: bool
    generation: int | None
    events: int

    def as_record(self):
        return {
            "observed": self.observed,
            "generation": self.generation,
            "events": self.events,
        }
