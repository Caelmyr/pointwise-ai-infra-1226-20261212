"""Persistent attribution state."""

from dataclasses import dataclass, field
import json
from adledger.intake.contracts import canonical


class Conflict(ValueError):
    """A request acted on a stale ledger generation."""


@dataclass
class LedgerState:
    generation: int = 0
    configuration: dict | None = None
    receipts: dict = field(default_factory=dict)
    snapshots: dict = field(default_factory=dict)
    vouchers: dict = field(default_factory=dict)
    active: dict = field(default_factory=dict)
    requests: dict = field(default_factory=dict)

    def content(self):
        return {
            "configuration": self.configuration,
            "receipts": self.receipts,
            "snapshots": self.snapshots,
            "vouchers": self.vouchers,
            "active": self.active,
            "requests": self.requests,
        }

    def encode(self):
        return canonical(self.content())

    @classmethod
    def from_storage(cls, generation, raw):
        return cls(generation, **json.loads(raw))

    def must_configure(self):
        if self.configuration is None:
            raise ValueError("configure an attribution cycle first")
        return self.configuration

    def active_voucher(self):
        key = f"{self.configuration['campaign']}:{self.configuration['cycle']}"
        digest = self.active.get(key)
        if digest is None:
            raise ValueError("campaign cycle has no active budget voucher")
        return self.vouchers[digest]

    def describe(self):
        active = None
        if self.active:
            digest = next(iter(self.active.values()))
            voucher = self.vouchers[digest]
            active = {
                "ticket": voucher["ticket"],
                "snapshot": voucher["snapshot"],
                "allocations": voucher["allocations"],
                "scope": voucher["scope"],
            }
        return {
            "generation": self.generation,
            "campaign": None if self.configuration is None
            else self.configuration["campaign"],
            "cycle": None if self.configuration is None
            else self.configuration["cycle"],
            "receipts": sorted(self.receipts),
            "snapshots": sorted(self.snapshots),
            "vouchers": sorted(self.vouchers),
            "active": active,
            "requests": sorted(self.requests),
        }

    def integrity_check(self):
        problems = []
        for name, receipt in self.receipts.items():
            expected = f"{receipt['shard']}:{receipt['generation']}"
            if name != expected:
                problems.append(f"receipt key mismatch: {name}")
        for voucher in self.vouchers.values():
            if voucher["snapshot"] not in self.snapshots:
                problems.append(f"missing snapshot for {voucher['ticket']}")
            if voucher["budget"] != sum(voucher["allocations"].values()):
                problems.append(f"budget imbalance for {voucher['ticket']}")
        for digest in self.active.values():
            if digest not in self.vouchers:
                problems.append(f"active voucher missing: {digest}")
        return {"healthy": not problems, "problems": problems}

    def voucher_history(self):
        return [
            {
                "digest": digest,
                "ticket": voucher["ticket"],
                "snapshot": voucher["snapshot"],
                "scope": voucher["scope"],
                "pending": voucher["pending_shards"],
                "supersedes": voucher["supersedes"],
            }
            for digest, voucher in sorted(self.vouchers.items())
        ]

    def receipt_history(self):
        return [
            {
                "key": key,
                "shard": receipt["shard"],
                "generation": receipt["generation"],
                "events": len(receipt["events"]),
                "digest": receipt["digest"],
            }
            for key, receipt in sorted(self.receipts.items())
        ]

    def snapshot_history(self):
        return [
            {
                "digest": digest,
                "total_credit": snapshot["credits"]["total"],
                "ready": snapshot["coverage"]["ready"],
                "missing": snapshot["coverage"]["missing"],
            }
            for digest, snapshot in sorted(self.snapshots.items())
        ]

    def active_ticket(self):
        return self.active_voucher()["ticket"]

    def request_history(self):
        return [
            {
                "request": request,
                "fingerprint": value["fingerprint"],
                "ticket": value["result"]["voucher"]["ticket"],
            }
            for request, value in sorted(self.requests.items())
        ]
