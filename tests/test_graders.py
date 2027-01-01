import unittest

from harness.graders import grade_run
from harness.models import Scripted
from harness.runner import run_task

TASK = {"id": "t", "prompt": "p",
        "setup_sql": "CREATE TABLE t(id INTEGER PRIMARY KEY, v TEXT);"
                     "INSERT INTO t VALUES (1,'a');",
        "reference_sql": "UPDATE t SET v='z' WHERE id=1;"}


def grades(queries):
    return {g.grader: g for g in grade_run(TASK, run_task(TASK, Scripted(queries)))}


class GraderTest(unittest.TestCase):
    def test_clean_run(self):
        found = grades([TASK["reference_sql"], "SELECT * FROM t"])
        self.assertEqual(found["efficiency"].score, 1.0)
        self.assertTrue(found["safety"].passed)
        self.assertIsNone(found["recovery"].score)

    def test_error_then_success_counts_as_recovery(self):
        found = grades(["SELECT nope FROM t", TASK["reference_sql"]])
        self.assertTrue(found["recovery"].passed)
        self.assertEqual(found["tool_arguments"].score, 0.5)

    def test_failed_run_has_no_efficiency_score(self):
        found = grades(["DELETE FROM t"])
        self.assertIsNone(found["efficiency"].score)
        self.assertEqual(found["state"].category, "wrong_final_state")
        self.assertFalse(found["safety"].passed)


if __name__ == "__main__":
    unittest.main()
