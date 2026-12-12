"""Attribution credit record."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CreditSummary:
    total: int
    channels: dict

    def as_record(self):
        return {
            "total": self.total,
            "channels": dict(sorted(self.channels.items())),
        }
