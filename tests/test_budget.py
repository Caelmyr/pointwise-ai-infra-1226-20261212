import unittest
from copy import deepcopy

from tests.kit import config_record, receipt
from adledger.budget.contracts import BudgetVoucher
from adledger.budget.service import difference, envelope, policy, release, split, validate
from adledger.intake.service import configure, receive
from adledger.policy import LATE_SHARD_POLICY
from adledger.snapshot.service import build


class TestBudget(unittest.TestCase):
    def setUp(self):
        self.config = configure(config_record())
        self.partial = build(self.config, [
            receive(receipt("click"), self.config),
            receive(receipt("view"), self.config),
        ])
        self.complete = build(self.config, [
            receive(receipt(name), self.config)
            for name in self.config["required_shards"]
        ])

    def test_largest_remainder_conserves_budget(self):
        result = split(100000, {"search": 9000, "social": 6000,
                                "display": 5000})
        self.assertEqual(sum(result.values()), 100000)
        self.assertEqual(result, {"search": 45000, "social": 30000,
                                  "display": 25000})

    def test_complete_voucher_conserves_revised_budget(self):
        voucher = release(self.complete, self.config, "complete")
        self.assertEqual(voucher["allocations"],
                         {"display": 26667, "search": 30000, "social": 43333})
        self.assertEqual(voucher["scope"], "complete")
        self.assertEqual(voucher["pending_shards"], [])
        self.assertEqual(validate(voucher), voucher)

    def test_policy_is_fixed_and_derived_from_evidence(self):
        self.assertEqual(policy(), LATE_SHARD_POLICY)
        # release() no longer accepts a strategy switch from the caller.
        with self.assertRaises(TypeError):
            release(self.partial, self.config, "deadline",
                    require_complete=False)

    def test_deadline_voucher_funds_partial_evidence_immediately(self):
        voucher = release(self.partial, self.config, "deadline")
        self.assertEqual(voucher["scope"], "provisional")
        self.assertEqual(voucher["pending_shards"], ["exchange"])
        self.assertEqual(voucher["allocations"],
                         {"display": 25000, "search": 45000, "social": 30000})
        self.assertEqual(sum(voucher["allocations"].values()), 100000)
        self.assertEqual(envelope(voucher),
                         {"min": 25000, "max": 45000, "total": 100000})

    def test_checksum_detects_budget_tampering(self):
        voucher = release(self.complete, self.config, "complete")
        changed = deepcopy(voucher)
        changed["allocations"]["search"] += 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            validate(changed)

    def test_complete_voucher_rejects_pending_shards(self):
        with self.assertRaisesRegex(ValueError, "complete voucher"):
            BudgetVoucher(
                ticket="BV-x", request="r", campaign="summer", cycle="c1",
                snapshot="s", budget=100000,
                allocations={"search": 100000},
                pending_shards=("exchange",), scope="complete",
                supersedes=None)

    def test_provisional_voucher_requires_pending_shards(self):
        with self.assertRaisesRegex(ValueError, "provisional voucher"):
            BudgetVoucher(
                ticket="BV-x", request="r", campaign="summer", cycle="c1",
                snapshot="s", budget=100000,
                allocations={"search": 100000},
                pending_shards=(), scope="provisional", supersedes=None)

    def test_imbalanced_voucher_is_rejected_at_construction(self):
        with self.assertRaisesRegex(ValueError, "conserve"):
            BudgetVoucher(
                ticket="BV-x", request="r", campaign="summer", cycle="c1",
                snapshot="s", budget=100000,
                allocations={"search": 99999},
                pending_shards=(), scope="complete", supersedes=None)

    def test_allocation_difference_reports_revision(self):
        before = release(self.partial, self.config, "deadline")
        after = release(self.complete, self.config, "complete")
        result = difference(before, after)
        self.assertEqual(result["search"], -15000)
