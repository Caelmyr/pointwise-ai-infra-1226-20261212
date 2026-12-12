import unittest
from copy import deepcopy

from tests.kit import config_record, event, receipt
from adledger.intake.service import configure, receive


class TestIntake(unittest.TestCase):
    def setUp(self):
        self.config = configure(config_record())

    def test_config_sorts_channels_and_shards(self):
        result = configure(config_record())
        self.assertEqual(result["channels"], ["display", "search", "social"])
        self.assertEqual(result["required_shards"], ["click", "exchange", "view"])

    def test_chunk_grouping_changes_receipt_digest_only_by_content(self):
        first = receive(receipt("click"), self.config)
        rows = list(first["events"])
        raw = receipt("click")
        raw["chunks"] = [
            [{"event": row["event"], "conversion": row["conversion"],
              "channel": row["channel"], "credit": row["credit"]}
             for row in rows[:2]],
            [{"event": row["event"], "conversion": row["conversion"],
              "channel": row["channel"], "credit": row["credit"]}
             for row in rows[2:]],
        ]
        second = receive(raw, self.config)
        self.assertEqual(first["digest"], second["digest"])

    def test_duplicate_event_collapses(self):
        rows = [event(1, 1, "search", 10), event(1, 1, "search", 10)]
        record = receive(receipt("click", rows), self.config)
        self.assertEqual(len(record["events"]), 1)

    def test_conflicting_duplicate_rejected(self):
        rows = [event(1, 1, "search", 10), event(1, 1, "search", 20)]
        with self.assertRaisesRegex(ValueError, "conflicting"):
            receive(receipt("click", rows), self.config)

    def test_unknown_channel_and_empty_shard_rejected(self):
        with self.assertRaisesRegex(ValueError, "undeclared"):
            receive(receipt("click", [event(1, 1, "mail", 1)]), self.config)
        with self.assertRaisesRegex(ValueError, "no events"):
            receive(receipt("click", []), self.config)

    def test_campaign_mismatch_rejected(self):
        raw = receipt("click")
        raw["campaign"] = "other"
        with self.assertRaisesRegex(ValueError, "another campaign"):
            receive(raw, self.config)
