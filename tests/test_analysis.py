import unittest

from harness.analysis import bootstrap, compare, sign_flip_test


class AnalysisTest(unittest.TestCase):
    def test_exact_p_values(self):
        self.assertEqual(sign_flip_test([1] * 5), 2 / 32)
        self.assertEqual(sign_flip_test([1] * 6), 2 / 64)
        self.assertEqual(sign_flip_test([0, 0, 1]), 1.0)

    def test_bootstrap_is_repeatable_and_bounded(self):
        self.assertEqual(bootstrap([0, 1, 1]), bootstrap([0, 1, 1]))
        self.assertEqual(bootstrap([1, 1, 1]), (1, 1))

    def test_only_shared_trials_are_paired(self):
        first = {"t": {0: (False, ""), 1: (False, "")}}
        second = {"t": {0: (True, "")}, "other": {0: (True, "")}}
        found = compare(first, second)
        self.assertEqual((found["tasks"], found["mean"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
