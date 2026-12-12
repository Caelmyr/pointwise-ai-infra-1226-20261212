"""Attribution operations shared by CLI and HTTP."""

from adledger.budget.service import release as issue_budget
from adledger.intake.contracts import digest, integer, key, object_fields
from adledger.intake.service import configure as configure_campaign
from adledger.intake.service import receive, record_key
from adledger.ledger.service import Ledger
from adledger.snapshot.service import build as build_snapshot
from adledger.snapshot.service import summary as snapshot_summary


def required(raw, *names):
    object_fields(raw, set(names), {"generation"})


def request_generation(raw):
    if "generation" not in raw:
        return None
    return integer(raw["generation"], "generation", 0, 2**53 - 1)


def configure(state, raw):
    required(raw, "config")
    candidate = configure_campaign(raw["config"])
    if candidate == state.configuration:
        return {"campaign": candidate["campaign"], "status": "unchanged"}
    if state.configuration is not None:
        raise ValueError("one ledger serves exactly one attributed cycle")
    state.configuration = candidate
    return {"campaign": candidate["campaign"], "status": "configured"}


def upload(state, raw):
    required(raw, "receipt")
    receipt = receive(raw["receipt"], state.must_configure())
    name = record_key(receipt)
    prior = state.receipts.get(name)
    if prior is not None and prior["digest"] != receipt["digest"]:
        raise ValueError("same shard generation carries different events")
    state.receipts[name] = receipt
    return {
        "shard": receipt["shard"],
        "generation": receipt["generation"],
        "events": len(receipt["events"]),
        "digest": receipt["digest"],
    }


def snapshot(state, raw):
    required(raw)
    record = build_snapshot(
        state.must_configure(), list(state.receipts.values()))
    state.snapshots[record["digest"]] = record
    return {
        "digest": record["digest"],
        "summary": snapshot_summary(record),
        "coverage": record["coverage"],
    }


def release(state, raw):
    required(raw, "request", "snapshot")
    request = key(raw["request"], "request")
    fingerprint = digest({"snapshot": raw["snapshot"]})
    prior = state.requests.get(request)
    if prior is not None:
        if prior["fingerprint"] != fingerprint:
            raise ValueError("release request already used another snapshot")
        return prior["result"]
    record = state.snapshots.get(raw["snapshot"])
    if record is None:
        raise ValueError("unknown attribution snapshot")
    active_key = (
        f"{record['campaign']}:{record['cycle']}")
    supersedes = state.active.get(active_key)
    voucher = issue_budget(
        record, state.must_configure(), request,
        require_complete=True, supersedes=supersedes)
    state.vouchers[voucher["digest"]] = voucher
    state.active[active_key] = voucher["digest"]
    result = {
        "request": request,
        "voucher": voucher,
        "supersedes": supersedes,
    }
    state.requests[request] = {
        "fingerprint": fingerprint,
        "result": result,
    }
    return result


class Workbench:
    MUTATIONS = {"configure": configure, "upload": upload,
                 "snapshot": snapshot, "release": release}
    READS = {"status", "active", "evidence", "history", "integrity"}

    def __init__(self, database):
        self.ledger = Ledger(database)

    def routes(self):
        return sorted([*self.MUTATIONS, *self.READS])

    def execute(self, action, data):
        if not isinstance(data, dict):
            raise ValueError("request payload must be an object")
        if action in self.MUTATIONS:
            return self.ledger.apply(
                action, lambda state: self.MUTATIONS[action](state, data),
                expected_generation=request_generation(data))
        state = self.ledger.state()
        if action == "status":
            object_fields(data, set())
            return state.describe()
        if action == "active":
            object_fields(data, set())
            return state.active_voucher()
        if action == "evidence":
            required(data, "snapshot")
            record = state.snapshots.get(data["snapshot"])
            if record is None:
                raise ValueError("unknown attribution snapshot")
            return record
        if action == "history":
            object_fields(data, set(), {"after", "limit"})
            return self.ledger.history(**data)
        if action == "integrity":
            object_fields(data, set())
            return state.integrity_check()
        raise ValueError(f"unknown operation: {action}")
