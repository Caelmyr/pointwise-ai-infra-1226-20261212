import unittest

from tests.kit import WorkbenchTest, config_record, receipt
from adledger.__main__ import respond
from adledger.ledger.contracts import Conflict
from adledger.workbench import Workbench


class TestWorkbench(WorkbenchTest):
    def test_complete_cycle_releases_budget_after_restart(self):
        evidence = self.complete_cycle()
        released = self.send(
            "release", request="budget", snapshot=evidence["digest"])
        restarted = Workbench(self.path)
        self.assertEqual(restarted.execute("active", {}),
                         released["voucher"])

    def test_partial_snapshot_funds_provisional_voucher(self):
        self.send("configure", config=config_record())
        for name in ("click", "view"):
            self.send("upload", receipt=receipt(name))
        partial = self.send("snapshot")
        released = self.send(
            "release", request="deadline", snapshot=partial["digest"])
        voucher = released["voucher"]
        self.assertEqual(voucher["scope"], "provisional")
        self.assertEqual(voucher["pending_shards"], ["exchange"])
        self.assertEqual(sum(voucher["allocations"].values()), 100000)
        self.assertEqual(released["policy"], "deadline-voucher")
        self.assertEqual(released["budget_range"]["total"], 100000)
        self.assertEqual(released["evidence"]["snapshot"], partial["digest"])

    def test_release_replay_is_idempotent(self):
        evidence = self.complete_cycle()
        first = self.send("release", request="budget", snapshot=evidence["digest"])
        generation = self.send("status")["generation"]
        again = self.send("release", request="budget", snapshot=evidence["digest"])
        self.assertEqual(again, first)
        self.assertEqual(self.send("status")["generation"], generation)

    def test_release_request_cannot_switch_snapshot(self):
        evidence = self.complete_cycle()
        self.send("release", request="budget", snapshot=evidence["digest"])
        with self.assertRaisesRegex(ValueError, "another snapshot"):
            self.send("release", request="budget", snapshot="other")

    def test_http_routes_expose_budget_actions(self):
        routes = respond(self.work, "GET", "/routes", {})[1]["post"]
        self.assertIn("/api/snapshot", routes)
        self.assertIn("/api/release", routes)
        self.assertEqual(respond(self.work, "POST", "/api/nope", {})[0], 404)

    def test_expected_ledger_conflict_is_reported(self):
        evidence = self.complete_cycle()
        with self.assertRaisesRegex(Conflict, "changed"):
            self.work.execute("snapshot", {"generation": 0})
