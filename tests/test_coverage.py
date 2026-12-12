import unittest

from tests.kit import config_record, receipt
from adledger.coverage.service import audit, difference, generations, missing
from adledger.intake.service import configure, receive


class TestCoverage(unittest.TestCase):
    def setUp(self):
        self.config = configure(config_record())

    def test_complete_shards_are_ready(self):
        receipts = [receive(receipt(name), self.config)
                    for name in self.config["required_shards"]]
        report = audit(self.config, receipts)
        self.assertTrue(report["ready"])
        self.assertEqual(missing(report), ())

    def test_missing_exchange_is_explicit(self):
        receipts = [receive(receipt(name), self.config)
                    for name in ("click", "view")]
        report = audit(self.config, receipts)
        self.assertEqual(report["missing"], ("exchange",))

    def test_generation_map_is_per_shard(self):
        receipts = [receive(receipt(name, generation=2), self.config)
                    for name in self.config["required_shards"]]
        self.assertEqual(generations(audit(self.config, receipts)),
                         {"click": 2, "exchange": 2, "view": 2})

    def test_coverage_difference_marks_new_shard(self):
        click = receive(receipt("click"), self.config)
        before = audit(self.config, [click])
        after = audit(self.config, [click, receive(receipt("view"), self.config)])
        self.assertIn("view", difference(before, after))

    def test_duplicate_shard_uses_latest_generation(self):
        receipts = [receive(receipt("click", generation=1), self.config),
                    receive(receipt("click", generation=2), self.config)]
        self.assertEqual(audit(self.config, receipts)["shards"]["click"]["generation"], 2)

    def test_empty_receipt_does_not_count_as_coverage(self):
        with self.assertRaisesRegex(ValueError, "no events"):
            receive(receipt("exchange", []), self.config)
