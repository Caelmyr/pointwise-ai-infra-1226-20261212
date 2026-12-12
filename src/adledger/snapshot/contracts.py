"""Sealed attribution evidence."""

from dataclasses import dataclass
from adledger.intake.contracts import digest


@dataclass(frozen=True)
class AttributionSnapshot:
    campaign: str
    cycle: str
    credits: dict
    coverage: dict
    provenance: dict

    def content(self):
        return {
            "campaign": self.campaign,
            "cycle": self.cycle,
            "credits": self.credits,
            "coverage": self.coverage,
            "provenance": self.provenance,
        }

    def as_record(self):
        content = self.content()
        return {**content, "digest": digest(content)}

    @classmethod
    def from_record(cls, record):
        names = ("campaign", "cycle", "credits", "coverage", "provenance")
        content = {name: record[name] for name in names}
        if digest(content) != record["digest"]:
            raise ValueError("attribution snapshot checksum is invalid")
        return cls(**content)
