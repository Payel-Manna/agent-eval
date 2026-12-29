import tempfile
import unittest
from pathlib import Path

import yaml

from harness.cache import Cached
from harness.models import TOOLS, Scripted
from harness.runner import run_task

TASK = yaml.safe_load(Path("tasks/cancel_stale_orders.yaml").read_text())


class CacheTest(unittest.TestCase):
    def test_second_run_replays_without_calling_the_model(self):
        def offline(messages):
            raise AssertionError("model was called")

        with tempfile.TemporaryDirectory() as directory:
            model = Scripted([TASK["reference_sql"]])
            first = run_task(TASK, Cached(model, "m", TOOLS, directory))
            second = run_task(TASK, Cached(offline, "m", TOOLS, directory))
        self.assertTrue(first["passed"])
        self.assertTrue(second["passed"])


if __name__ == "__main__":
    unittest.main()
