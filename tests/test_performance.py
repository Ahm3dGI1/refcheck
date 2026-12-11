import unittest
from unittest.mock import patch

from benchmarks.comparison_cases import reject_equivalent, reject_original

from refcheck.checkers.compare import compare_with_performance
from refcheck.checkers.performance import get_performance


class PerformanceTests(unittest.TestCase):
    def test_average_and_repetition_count(self):
        calls = []

        def target(value):
            calls.append(value)

        with patch(
            "refcheck.checkers.performance.perf_counter", side_effect=[10, 12, 20, 24]
        ):
            average = get_performance(target, (7,), num_executions=2)

        self.assertEqual(average, 3.0)
        self.assertEqual(calls, [7, 7])

    def test_mutable_arguments_start_fresh_each_repetition(self):
        lengths = []

        def target(values):
            lengths.append(len(values))
            values.append(1)

        inputs = ([],)
        get_performance(target, inputs, num_executions=2)

        self.assertEqual(lengths, [0, 0])
        self.assertEqual(inputs, ([],))

    def test_non_positive_repetitions_are_rejected(self):
        for repetitions in (0, -1):
            with self.subTest(repetitions=repetitions), self.assertRaises(ValueError):
                get_performance(lambda: None, (), repetitions)

    def test_comparison_passes_original_arguments_to_timing(self):
        calls = []

        def original(value):
            calls.append(("original", value))
            return value + 1

        def migrated(value):
            calls.append(("migrated", value))
            return 1 + value

        with patch(
            "refcheck.checkers.performance.perf_counter", side_effect=[1, 3, 5, 8]
        ):
            result = compare_with_performance(
                original, migrated, (7,), num_executions=1
            )

        # Each function runs once for comparison and once for timing.
        self.assertCountEqual(calls, [("original", 7), ("migrated", 7)] * 2)
        self.assertFalse(result.return_diff)
        self.assertEqual(result.performance_original, 2.0)
        self.assertEqual(result.performance_migrated, 3.0)

    def test_exception_cases_are_not_timed(self):
        result = compare_with_performance(
            reject_original, reject_equivalent, (1,), num_executions=2
        )

        self.assertFalse(result.return_diff)
        self.assertIsNone(result.performance_original)
        self.assertIsNone(result.performance_migrated)
