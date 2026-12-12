"""Budget allocation voucher."""

from dataclasses import dataclass
from adledger.intake.contracts import digest
from adledger.policy import PROVISIONAL_SCOPE, SCOPES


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

    def __post_init__(self):
        if self.scope not in SCOPES:
            raise ValueError("budget voucher carries an unknown scope")
        if self.scope == PROVISIONAL_SCOPE and not self.pending_shards:
            raise ValueError("provisional voucher must list pending shards")
        if self.scope != PROVISIONAL_SCOPE and self.pending_shards:
            raise ValueError("complete voucher cannot carry pending shards")
        if self.budget <= 0:
            raise ValueError("budget voucher must cover a positive budget")
        if sum(self.allocations.values()) != self.budget:
            raise ValueError("budget voucher does not conserve the campaign budget")
        if any(amount < 0 for amount in self.allocations.values()):
            raise ValueError("budget allocation cannot be negative")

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
        content["pending_shards"] = tuple(content["pending_shards"])
        return cls(**content)
