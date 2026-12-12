"""Budget allocation voucher."""

from dataclasses import dataclass
from adledger.intake.contracts import digest


@dataclass(frozen=True)
class BudgetVoucher:
    ticket: str
    request: str
    campaign: str
    cycle: str
    snapshot: str
    budget: int
    allocations: dict
    pending_shards: tuple
    scope: str
    supersedes: str | None

    def content(self):
        return {
            "ticket": self.ticket,
            "request": self.request,
            "campaign": self.campaign,
            "cycle": self.cycle,
            "snapshot": self.snapshot,
            "budget": self.budget,
            "allocations": dict(sorted(self.allocations.items())),
            "pending_shards": list(self.pending_shards),
            "scope": self.scope,
            "supersedes": self.supersedes,
        }

    def as_record(self):
        content = self.content()
        return {**content, "digest": digest(content)}

    @classmethod
    def from_record(cls, record):
        names = ("ticket", "request", "campaign", "cycle", "snapshot",
                 "budget", "allocations", "pending_shards", "scope",
                 "supersedes")
        content = {name: record[name] for name in names}
        if digest(content) != record["digest"]:
            raise ValueError("budget voucher checksum is invalid")
        return cls(**content)
