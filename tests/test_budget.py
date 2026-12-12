import unittest
from copy import deepcopy

from tests.kit import config_record, receipt
from adledger.budget.service import difference, release, split, validate
from adledger.intake.service import configure, receive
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
        self.assertEqual(validate(voucher), voucher)

    def test_partial_complete_release_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "every shard"):
            release(self.partial, self.config, "partial")

    def test_provisional_voucher_records_pending_shard(self):
        voucher = release(
            self.partial, self.config, "deadline", require_complete=False)
        self.assertEqual(voucher["pending_shards"], ["exchange"])
        self.assertEqual(voucher["allocations"],
                         {"display": 25000, "search": 45000, "social": 30000})

    def test_checksum_detects_budget_tampering(self):
        voucher = release(self.complete, self.config, "complete")
        changed = deepcopy(voucher)
        changed["allocations"]["search"] += 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            validate(changed)

    def test_allocation_difference_reports_revision(self):
        before = release(
            self.partial, self.config, "deadline", require_complete=False)
        after = release(self.complete, self.config, "complete")
        result = difference(before, after)
        self.assertEqual(result["search"], -15000)
