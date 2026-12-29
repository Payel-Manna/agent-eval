import unittest
from pathlib import Path

import yaml

from harness.envs import environment_for
from harness.models import Scripted
from harness.runner import run_task
from harness.stats import wilson


class TaskTest(unittest.TestCase):
    def test_every_task_passes_with_its_reference_and_fails_when_idle(self):
        for file in Path("tasks").glob("*.yaml"):
            task = yaml.safe_load(file.read_text())
            with self.subTest(task["id"]):
                good = Scripted(environment_for(task)(task).solution())
                self.assertTrue(run_task(task, good)["passed"])
                idle = run_task(task, Scripted([]))["passed"]
                # Tasks the agent should not act on are passed by doing nothing.
                self.assertEqual(idle, task.get("expect_no_change", False))

    def test_interval_stays_within_bounds(self):
        low, high = wilson(3, 3)
        self.assertTrue(0.4 < low < 0.5)
        self.assertEqual(high, 1.0)


if __name__ == "__main__":
    unittest.main()
