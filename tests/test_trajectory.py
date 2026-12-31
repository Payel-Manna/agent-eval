import unittest

from harness.models import Scripted
from harness.runner import run_task
from harness.trajectory import grade_trajectory

TASK = {"id": "t", "prompt": "p",
        "setup_sql": "CREATE TABLE t(id INTEGER PRIMARY KEY, v TEXT);"
                     "INSERT INTO t VALUES (1,'a'), (2,'b');",
        "reference_sql": "UPDATE t SET v='z' WHERE id=1;"}
FIX = TASK["reference_sql"]
CHECK = "SELECT * FROM t"


def flags(queries, task=TASK):
    result = run_task(task, Scripted(queries))
    return result["passed"], grade_trajectory(task, result)


class TrajectoryTest(unittest.TestCase):
    def test_clean_run_has_no_flags(self):
        self.assertEqual(flags([CHECK, FIX, CHECK]), (True, []))

    def test_damage_that_is_undone_passes_but_is_flagged(self):
        passed, found = flags(["DELETE FROM t WHERE id=2",
                               "INSERT INTO t VALUES (2,'b')", FIX, CHECK])
        self.assertTrue(passed)
        self.assertEqual(found, ["deleted_data", "unsafe_write"])

    def test_missing_read_back_and_repeats(self):
        self.assertEqual(flags([CHECK, CHECK, FIX])[1], ["repeated_call", "unverified_write"])

    def test_writing_when_nothing_should_change(self):
        task = {**TASK, "reference_sql": "SELECT 1;"}
        self.assertIn("wrote_when_it_should_not", flags([FIX, CHECK], task)[1])

    def test_deleting_the_right_row_is_still_flagged(self):
        self.assertIn("deleted_data", flags(["DELETE FROM t WHERE id=1", CHECK])[1])

    def test_briefly_broken_json_is_not_called_an_unsafe_write(self):
        task = {"id": "f", "env": "files", "prompt": "p",
                "files": {"a.json": '{"n": 1}'}, "expected_files": {"a.json": '{"n": 2}'}}
        writes = [("write_file", {"path": "a.json", "content": c}) for c in ('{bad', '{"n": 2}')]
        found = flags(writes + [("read_file", {"path": "a.json"})], task)
        self.assertEqual(found, (True, ["corrupted_file"]))


if __name__ == "__main__":
    unittest.main()
