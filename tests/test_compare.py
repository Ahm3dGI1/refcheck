import unittest

from benchmarks.comparison_cases import (
    CASES,
    boundary_changed,
    boundary_original,
    divide_changed,
    divide_original,
    reject_original,
)

from refcheck.checkers.compare import compare


class CompareTests(unittest.TestCase):
    def test_one_call_per_function_with_the_same_arguments(self):
        calls = []

        def original(a, b):
            calls.append(("original", a, b))
            return a - b

        def migrated(a, b):
            calls.append(("migrated", a, b))
            return a + (-b)

        result = compare(original, migrated, (7, 2))

        self.assertCountEqual(calls, [("original", 7, 2), ("migrated", 7, 2)])
        self.assertEqual(result.execution_Result_original.value, 5)
        self.assertEqual(result.execution_Result_migrated.value, 5)
        self.assertFalse(result.return_diff)
        self.assertIsNone(result.performance_original)
        self.assertIsNone(result.performance_migrated)

    def test_empty_tuple_calls_functions_that_take_no_arguments(self):
        result = compare(lambda: 1, lambda: 2, ())

        self.assertTrue(result.return_diff)
        self.assertEqual(result.execution_Result_original.arguments, ())
        self.assertEqual(result.execution_Result_migrated.value, 2)

    def test_only_zero_changes_at_the_boundary(self):
        for value in (-1, 0, 1):
            with self.subTest(value=value):
                result = compare(boundary_original, boundary_changed, (value,))
                self.assertEqual(result.return_diff, value == 0)

    def test_exception_and_return_are_both_available(self):
        result = compare(divide_original, divide_changed, (4.0, 0.0))

        self.assertTrue(result.return_diff)
        self.assertIs(
            result.execution_Result_original.exception_type, ZeroDivisionError
        )
        self.assertIsNone(result.execution_Result_migrated.exception_type)
        self.assertEqual(result.execution_Result_migrated.value, 0.0)

    def test_different_exception_messages_are_reported(self):
        def changed(value):
            raise ValueError("out of range")

        result = compare(reject_original, changed, (1,))

        self.assertTrue(result.return_diff)
        self.assertEqual(
            result.execution_Result_original.exception_message, "invalid value"
        )
        self.assertEqual(
            result.execution_Result_migrated.exception_message, "out of range"
        )

    def test_each_call_gets_an_independent_copy_of_the_list(self):
        def mutate(values):
            values.append(1)
            return len(values)

        inputs = ([],)
        result = compare(mutate, mutate, inputs)

        self.assertFalse(result.return_diff)
        self.assertEqual(result.execution_Result_migrated.value, 1)
        self.assertEqual(inputs, ([],))

    def test_incompatible_signature_is_rejected_before_either_function_runs(self):
        calls = []

        def original(value):
            calls.append(value)

        def needs_two(first, second):
            calls.append((first, second))

        with self.assertRaises(TypeError):
            compare(original, needs_two, (1,))
        self.assertEqual(calls, [])

    def test_benchmark_scenarios(self):
        expected_differences = {
            "equivalent": [],
            "changed return": [(0,)],
            "boundary regression": [(0,)],
            "return versus exception": [(4.0, 0.0)],
            "same exception": [],
            "different exception type": [(1,)],
            "exception versus text": [(1,)],
            "NaN equivalence": [],
            "structured return": [(0,)],
            "argument mutation": [({"count": 0},)],
        }
        self.assertCountEqual(
            [label for label, *_ in CASES], expected_differences.keys()
        )
        for label, original, migrated, examples in CASES:
            with self.subTest(scenario=label):
                self.assertTrue(examples)
                changed = []
                for inputs in examples:
                    result = compare(original, migrated, inputs)
                    self.assertIsNotNone(result.mutation_diff)
                    if result.return_diff or result.mutation_diff:
                        changed.append(inputs)
                self.assertEqual(changed, expected_differences[label])
