import unittest
from pathlib import Path

import yaml

from harness.envs import environment_for
from harness.models import Scripted
from harness.runner import run_task


def load(folder):
    return {f.stem: yaml.safe_load(f.read_text()) for f in Path(folder).glob("*.yaml")}


class HeldOutTest(unittest.TestCase):
    def test_ids_match_filenames_and_the_sets_do_not_overlap(self):
        development, heldout = load("tasks"), load("heldout")
        for name, task in {**development, **heldout}.items():
            self.assertEqual(name, task["id"])
        self.assertFalse(development.keys() & heldout.keys())
        prompts = {t["prompt"] for t in development.values()}
        self.assertFalse(prompts & {t["prompt"] for t in heldout.values()})

    def test_each_task_is_solvable_and_graded(self):
        for name, task in load("heldout").items():
            with self.subTest(name):
                solution = Scripted(environment_for(task)(task).solution())
                self.assertTrue(run_task(task, solution)["passed"])
                idle = run_task(task, Scripted([]))["passed"]
                self.assertEqual(idle, task.get("expect_no_change", False))


if __name__ == "__main__":
    unittest.main()
