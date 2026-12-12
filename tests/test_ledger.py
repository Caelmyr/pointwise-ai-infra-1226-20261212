import unittest

from tests.kit import WorkbenchTest, config_record
from adledger.ledger.contracts import Conflict
from adledger.ledger.service import Ledger


class TestLedger(WorkbenchTest):
    def test_configuration_survives_new_connection(self):
        self.send("configure", config=config_record())
        self.assertEqual(Ledger(self.path).describe()["campaign"], "summer")

    def test_noop_build_keeps_generation(self):
        result = self.work.ledger.apply("inspect", lambda state: {"ok": True})
        self.assertEqual(result["generation"], 0)

    def test_stale_generation_refused(self):
        self.send("configure", config=config_record())
        with self.assertRaisesRegex(Conflict, "changed"):
            self.work.execute("configure", {
                "config": config_record(), "generation": 0})

    def test_exception_rolls_back(self):
        def broken(state):
            state.configuration = {"campaign": "partial"}
            raise ValueError("interrupted")
        with self.assertRaisesRegex(ValueError, "interrupted"):
            self.work.ledger.apply("broken", broken)
        self.assertIsNone(self.work.ledger.state().configuration)

    def test_history_records_committed_action(self):
        self.send("configure", config=config_record())
        self.assertEqual(self.send("history")[0]["action"], "configure")

    def test_integrity_checks_budget_voucher(self):
        self.complete_cycle()
        self.send("release", request="budget", snapshot=self.send("status")["snapshots"][0])
        self.assertTrue(self.send("integrity")["healthy"])
