import unittest

from tests.kit import config_record, receipt
from adledger.credit.service import difference, manifest, share, total
from adledger.dedup.service import unique
from adledger.intake.service import configure, receive


class TestCredit(unittest.TestCase):
    def setUp(self):
        self.config = configure(config_record())
        self.rows = unique([
            receive(receipt(name), self.config)
            for name in ("click", "view", "exchange")
        ])

    def test_channel_credits_are_exact(self):
        result = total(self.rows, self.config["channels"])
        self.assertEqual(result, {
            "total": 30000,
            "channels": {"display": 8000, "search": 9000, "social": 13000},
        })

    def test_channel_shares_are_reported(self):
        result = share(total(self.rows, self.config["channels"]))
        self.assertEqual(result["search"]["share_bps"], 3000)

    def test_manifest_names_nonzero_channels(self):
        result = manifest(total(self.rows, self.config["channels"]))
        self.assertEqual(result["nonzero"], ["display", "search", "social"])

    def test_credit_difference_tracks_late_shard(self):
        before = total([row for row in self.rows if row.shard != "exchange"],
                       self.config["channels"])
        after = total(self.rows, self.config["channels"])
        self.assertEqual(difference(before, after)["social"], 7000)

    def test_empty_channel_is_preserved(self):
        result = total([row for row in self.rows if row.channel != "display"],
                       self.config["channels"])
        self.assertEqual(result["channels"]["display"], 0)

    def test_order_does_not_change_credit(self):
        self.assertEqual(total(self.rows, self.config["channels"]),
                         total(tuple(reversed(self.rows)),
                               self.config["channels"]))
