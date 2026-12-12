from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from adledger.workbench import Workbench


def config_record():
    return {
        "campaign": "summer",
        "cycle": "c1",
        "budget": 100000,
        "channels": ["search", "social", "display"],
        "required_shards": ["click", "view", "exchange"],
    }


def event(event_id, conversion, channel, credit):
    return {"event": event_id, "conversion": conversion,
            "channel": channel, "credit": credit}


def receipt(shard, rows=None, generation=1):
    defaults = {
        "click": [event(1, 101, "search", 4000),
                  event(2, 101, "social", 6000),
                  event(3, 102, "search", 5000)],
        "view": [event(4, 102, "display", 5000)],
        "exchange": [event(5, 103, "social", 7000),
                     event(6, 103, "display", 3000)],
    }
    return {
        "campaign": "summer",
        "cycle": "c1",
        "shard": shard,
        "generation": generation,
        "chunks": [defaults[shard] if rows is None else rows],
    }


class WorkbenchTest(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "adledger.db"
        self.work = Workbench(self.path)

    def send(self, action, **data):
        value = self.work.execute(action, data)
        return value.get("result", value) if isinstance(value, dict) else value

    def complete_cycle(self):
        self.send("configure", config=config_record())
        for shard in ("click", "view", "exchange"):
            self.send("upload", receipt=receipt(shard))
        return self.send("snapshot")
