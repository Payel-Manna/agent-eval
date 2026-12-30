import json
import unittest

from harness.models import Scripted
from harness.runner import run_task

TASK = {"id": "t", "env": "files", "prompt": "Set the version to 2.",
        "files": {"app.json": '{"version": 1, "debug": false}'},
        "expected_files": {"app.json": '{"version": 2, "debug": false}'}}


def write(content):
    return ("write_file", {"path": "app.json", "content": content})


BAD = write('{"version": 2, "debug": true}')
GOOD = write('{"version": 2, "debug": false}')


class GuardTest(unittest.TestCase):
    def test_bad_write_succeeds_without_guard(self):
        self.assertFalse(run_task(TASK, Scripted([BAD]))["passed"])

    def test_guard_blocks_it_and_allows_a_correct_retry(self):
        result = run_task(TASK, Scripted([BAD, GOOD]), guard=True)
        self.assertTrue(result["passed"])
        blocked = [e for e in result["trace"] if e.get("result", {}).get("blocked")]
        self.assertEqual(len(blocked), 1)

    def test_removing_the_key_or_breaking_the_json_is_blocked(self):
        for content in ('{"version": 2}', '{"version": 2, "debug": true'):
            result = run_task(TASK, Scripted([write(content)]), guard=True)
            self.assertTrue(result["trace"][1]["result"]["blocked"])

    def test_approved_key_can_change(self):
        task = {**TASK, "approved_keys": ["debug"], "expected_files":
                {"app.json": json.dumps({"version": 2, "debug": True})}}
        self.assertTrue(run_task(task, Scripted([BAD]), guard=True)["passed"])


if __name__ == "__main__":
    unittest.main()
