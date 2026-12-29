import tempfile
import unittest
from pathlib import Path

import yaml

from ci_check import collect, regressions
from harness.cache import Cached
from harness.models import TOOLS, Scripted
from harness.runner import run_task

TASK = yaml.safe_load(Path("tasks/cancel_stale_orders.yaml").read_text())
TASKS = {TASK["id"]: TASK}


class CiTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        model = Scripted([TASK["reference_sql"]])
        run_task(TASK, Cached(model, "m", TOOLS, self.directory.name))
        self.expected = collect(TASKS, "m", self.directory.name)

    def test_unchanged_code_has_no_regressions(self):
        self.assertEqual(list(self.expected.values()), [True])
        self.assertEqual(regressions(self.expected, TASKS, "m", self.directory.name), [])

    def test_a_changed_grading_rule_is_caught(self):
        changed = {TASK["id"]: {**TASK, "reference_sql": "DELETE FROM orders;"}}
        problems = regressions(self.expected, changed, "m", self.directory.name)
        self.assertIn("used to pass", problems[0])


if __name__ == "__main__":
    unittest.main()
