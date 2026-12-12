import unittest

from tests.kit import config_record, event, receipt
from adledger.dedup.service import duplicates, provenance, unique
from adledger.intake.service import configure, receive


class TestDedup(unittest.TestCase):
    def setUp(self):
        self.config = configure(config_record())
        self.receipts = [receive(receipt(name), self.config)
                         for name in ("click", "view", "exchange")]

    def test_cross_shard_events_are_unique(self):
        rows = unique(self.receipts)
        self.assertEqual(len(rows), 6)
        self.assertEqual(len({row.event for row in rows}), 6)

    def test_same_event_across_shards_collapses(self):
        repeated = receive(receipt("view", [event(1, 101, "search", 4000)]),
                           self.config)
        rows = unique([self.receipts[0], repeated])
        self.assertEqual(len(rows), 3)
        self.assertEqual(duplicates([self.receipts[0], repeated]), (1,))

    def test_conflicting_cross_shard_event_rejected(self):
        changed = receive(receipt("view", [event(1, 101, "search", 5000)]),
                          self.config)
        with self.assertRaisesRegex(ValueError, "conflict"):
            unique([self.receipts[0], changed])

    def test_provenance_tracks_generation(self):
        result = provenance(unique(self.receipts))
        self.assertEqual(result["click:1"]["events"], 3)
        self.assertEqual(result["exchange:1"]["conversions"], [103])

    def test_order_is_stable(self):
        self.assertEqual(unique(self.receipts),
                         unique(list(reversed(self.receipts))))

    def test_event_ids_carry_source_shard(self):
        rows = unique(self.receipts)
        self.assertEqual({row.shard for row in rows},
                         {"click", "view", "exchange"})
