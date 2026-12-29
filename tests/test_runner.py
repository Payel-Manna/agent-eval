import unittest
from pathlib import Path

import yaml

from harness.models import Scripted
from harness.runner import run_task

TASK = yaml.safe_load(Path("tasks/cancel_stale_orders.yaml").read_text())


class RunnerTest(unittest.TestCase):
    def test_correct_agent_passes(self):
        self.assertTrue(run_task(TASK, Scripted([TASK["reference_sql"]]))["passed"])

    def test_overreaching_agent_fails(self):
        model = Scripted(["UPDATE orders SET status='cancelled' WHERE status='pending'"])
        self.assertFalse(run_task(TASK, model)["passed"])

    def test_idle_agent_fails(self):
        self.assertFalse(run_task(TASK, Scripted([]))["passed"])

    def test_attach_is_blocked(self):
        result = run_task(TASK, Scripted(["ATTACH 'x.db' AS x"]))
        self.assertFalse(result["trace"][1]["result"]["ok"])


if __name__ == "__main__":
    unittest.main()
