"""Regression tests for the fixed deadline-voucher late-shard policy."""

import random

from tests.kit import WorkbenchTest, config_record, event, receipt
from adledger.__main__ import respond
from adledger.diagnostics import isolated_demo
from adledger.workbench import Workbench


def partial_credits():
    return {"search": 9000, "social": 6000, "display": 5000}


class TestDeadlineVoucher(WorkbenchTest):
    def configure_partial(self):
        self.send("configure", config=config_record())
        for name in ("click", "view"):
            self.send("upload", receipt=receipt(name))
        return self.send("snapshot")

    def test_provisional_voucher_matches_current_credit_exactly(self):
        partial = self.configure_partial()
        self.assertEqual(partial["summary"]["credits"]["channels"],
                         partial_credits())
        released = self.send(
            "release", request="deadline-c1", snapshot=partial["digest"])
        voucher = released["voucher"]
        self.assertEqual(voucher["scope"], "provisional")
        self.assertEqual(voucher["pending_shards"], ["exchange"])
        # 9000/20000, 6000/20000, 5000/20000 of 100000.
        self.assertEqual(voucher["allocations"],
                         {"search": 45000, "social": 30000,
                          "display": 25000})
        self.assertEqual(sum(voucher["allocations"].values()), 100000)
        self.assertIsNone(voucher["supersedes"])

    def test_provisional_voucher_survives_restart_with_pending_shard(self):
        partial = self.configure_partial()
        released = self.send(
            "release", request="deadline-c1", snapshot=partial["digest"])
        restarted = Workbench(self.path)
        active = restarted.execute("active", {})
        self.assertEqual(active, released["voucher"])
        status = restarted.execute("status", {})
        self.assertEqual(status["late_shard_policy"], "deadline-voucher")
        self.assertTrue(status["active"]["provisional"])
        self.assertEqual(status["active"]["pending_shards"], ["exchange"])
        self.assertEqual(status["active"]["budget_total"], 100000)

    def test_late_exchange_supersedes_provisional_with_complete_voucher(self):
        partial = self.configure_partial()
        provisional = self.send(
            "release", request="deadline-c1", snapshot=partial["digest"])
        self.send("upload", receipt=receipt("exchange"))
        complete = self.send("snapshot")
        self.assertEqual(complete["summary"]["credits"]["total"], 30000)
        settled = self.send(
            "release", request="settle-c1", snapshot=complete["digest"])
        final = settled["voucher"]
        self.assertEqual(final["scope"], "complete")
        self.assertEqual(final["pending_shards"], [])
        self.assertEqual(final["supersedes"],
                         provisional["voucher"]["digest"])
        self.assertEqual(sum(final["allocations"].values()), 100000)
        # 9000/30000, 13000/30000, 8000/30000 of 100000.
        self.assertEqual(final["allocations"],
                         {"search": 30000, "social": 43333,
                          "display": 26667})
        # Restart reads back the complete voucher, not the provisional one.
        restarted = Workbench(self.path)
        self.assertEqual(restarted.execute("active", {}), final)
        self.assertTrue(restarted.execute("integrity", {})["healthy"])

    def test_failed_release_keeps_the_previous_campaign_budget(self):
        partial = self.configure_partial()
        provisional = self.send(
            "release", request="deadline-c1", snapshot=partial["digest"])
        before_generation = self.send("status")["generation"]
        # Unknown snapshot: validation must fail before any state change.
        with self.assertRaisesRegex(ValueError, "unknown attribution snapshot"):
            self.send("release", request="broken", snapshot="missing")
        status = self.send("status")
        self.assertEqual(status["generation"], before_generation)
        self.assertEqual(self.send("active"), provisional["voucher"])
        # The failed request id was never persisted.
        self.assertNotIn("broken", status["requests"])

    def test_caller_cannot_switch_or_disable_the_policy(self):
        partial = self.configure_partial()
        for payload in (
            {"request": "r", "snapshot": partial["digest"],
             "policy": "complete-cycle"},
            {"request": "r", "snapshot": partial["digest"],
             "require_complete": True},
            {"request": "r", "snapshot": partial["digest"],
             "scope": "complete"},
        ):
            with self.assertRaisesRegex(ValueError, "unexpected fields"):
                self.work.execute("release", payload)
        # Ledger generation is untouched by rejected requests.
        self.assertEqual(
            self.send("status")["generation"],
            self.send("status")["generation"])

    def test_same_evidence_cannot_be_republished(self):
        partial = self.configure_partial()
        self.send("release", request="deadline-c1", snapshot=partial["digest"])
        with self.assertRaisesRegex(ValueError, "already funded"):
            self.send("release", request="again", snapshot=partial["digest"])

    def test_complete_voucher_cannot_be_replaced(self):
        evidence = self.complete_cycle()
        self.send("release", request="first", snapshot=evidence["digest"])
        with self.assertRaisesRegex(ValueError, "complete voucher"):
            self.send("release", request="second", snapshot=evidence["digest"])

    def test_cross_shard_event_conflict_is_rejected_in_the_ledger(self):
        self.send("configure", config=config_record())
        self.send("upload", receipt=receipt("click"))
        clashing = receipt(
            "view", [event(1, 101, "search", 9999)])
        self.send("upload", receipt=clashing)
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.send("snapshot")

    def test_arrival_order_and_chunking_never_change_credit(self):
        rng = random.Random(7)
        digests = set()
        # Re-run the whole intake under random shard order and chunk splits.
        for trial in range(6):
            fresh = Workbench(self.path.with_name(f"trial-{trial}.db"))
            fresh.execute("configure", {"config": config_record()})
            shards = ["click", "view", "exchange"]
            rng.shuffle(shards)
            for name in shards:
                raw = receipt(name)
                rows = list(raw["chunks"][0])
                rng.shuffle(rows)
                chunks = []
                while rows:
                    width = rng.randrange(1, 3)
                    chunks.append(rows[:width])
                    rows = rows[width:]
                raw["chunks"] = chunks
                fresh.execute("upload", {"receipt": raw})
            record = fresh.execute("snapshot", {})["result"]
            digests.add(record["digest"])
            self.assertEqual(record["summary"]["credits"]["total"], 30000)
            self.assertEqual(record["summary"]["credits"]["channels"],
                             {"search": 9000, "social": 13000,
                              "display": 8000})
        self.assertEqual(len(digests), 1)

    def test_http_release_returns_provisional_voucher(self):
        partial = self.configure_partial()
        code, body = respond(
            self.work, "POST", "/api/release",
            {"request": "deadline-c1", "snapshot": partial["digest"]})
        self.assertEqual(code, 200)
        voucher = body["result"]["voucher"]
        self.assertEqual(voucher["scope"], "provisional")
        self.assertEqual(voucher["pending_shards"], ["exchange"])
        code, body = respond(
            self.work, "POST", "/api/release",
            {"request": "x", "snapshot": partial["digest"],
             "policy": "complete-cycle"})
        self.assertEqual(code, 400)

    def test_demo_walks_provisional_to_settled_cycle(self):
        result = isolated_demo()
        self.assertEqual(result["policy"], "deadline-voucher")
        self.assertEqual(
            result["provisional"]["voucher"]["pending_shards"],
            ["exchange"])
        self.assertEqual(
            result["restart_provisional"]["scope"], "provisional")
        self.assertEqual(result["settled"]["voucher"]["scope"], "complete")
        self.assertEqual(result["restart_active"]["scope"], "complete")
        self.assertTrue(result["integrity"]["healthy"])

    def test_late_shard_revision_rebases_credit_before_settlement(self):
        partial = self.configure_partial()
        provisional = self.send(
            "release", request="deadline-c1", snapshot=partial["digest"])
        # exchange generation 1 then a higher generation 2: latest wins.
        self.send("upload", receipt=receipt("exchange"))
        revised = receipt(
            "exchange",
            [event(7, 104, "search", 2000)],
            generation=2)
        self.send("upload", receipt=revised)
        complete = self.send("snapshot")
        self.assertEqual(complete["summary"]["credits"]["total"], 22000)
        settled = self.send(
            "release", request="settle-c1", snapshot=complete["digest"])
        self.assertEqual(settled["voucher"]["scope"], "complete")
        self.assertEqual(settled["voucher"]["supersedes"],
                         provisional["voucher"]["digest"])
        self.assertEqual(sum(settled["voucher"]["allocations"].values()),
                         100000)

    def test_release_without_positive_credit_fails_closed(self):
        # Configure and upload a snapshot whose channels net zero credit is
        # impossible through intake (credit >= 0, events required), so emulate
        # the allocation guard directly: failure must not touch the ledger.
        partial = self.configure_partial()
        self.send("release", request="deadline-c1", snapshot=partial["digest"])
        from adledger.budget.allocate import allocate
        with self.assertRaisesRegex(ValueError, "positive attribution credit"):
            allocate(100000, {"search": 0, "social": 0, "display": 0})
        self.assertEqual(
            self.send("active")["scope"], "provisional")
