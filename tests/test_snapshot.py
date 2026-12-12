import unittest
from copy import deepcopy

from tests.kit import config_record, receipt
from adledger.intake.service import configure, receive
from adledger.snapshot.contracts import AttributionSnapshot
from adledger.snapshot.service import build, compare, summary


class TestSnapshot(unittest.TestCase):
    def setUp(self):
        self.config = configure(config_record())

    def partial(self):
        return build(self.config, [
            receive(receipt("click"), self.config),
            receive(receipt("view"), self.config),
        ])

    def complete(self):
        return build(self.config, [
            receive(receipt(name), self.config)
            for name in self.config["required_shards"]
        ])

    def test_partial_snapshot_has_settled_credit(self):
        record = self.partial()
        self.assertEqual(record["credits"]["total"], 20000)
        self.assertEqual(record["coverage"]["missing"], ("exchange",))

    def test_complete_snapshot_has_full_credit(self):
        record = self.complete()
        self.assertEqual(record["credits"]["total"], 30000)
        self.assertTrue(record["coverage"]["ready"])

    def test_checksum_detects_tampering(self):
        record = self.complete()
        changed = deepcopy(record)
        changed["credits"]["total"] += 1
        with self.assertRaisesRegex(ValueError, "checksum"):
            AttributionSnapshot.from_record(changed)

    def test_snapshot_difference_reports_late_credit(self):
        result = compare(self.partial(), self.complete())
        self.assertEqual(result["credits"]["social"], 7000)
        self.assertEqual(result["missing_after"], [])

    def test_summary_exposes_pending_shards(self):
        result = summary(self.partial())
        self.assertEqual(result["missing"], ("exchange",))

    def test_latest_revision_replaces_same_shard(self):
        changed = receive(receipt(
            "exchange", [{"event": 7, "conversion": 104,
                          "channel": "search", "credit": 1000}],
            generation=2), self.config)
        record = build(self.config, [
            receive(receipt("click"), self.config),
            receive(receipt("view"), self.config),
            receive(receipt("exchange"), self.config), changed,
        ])
        self.assertEqual(record["credits"]["total"], 21000)
