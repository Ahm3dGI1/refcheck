import unittest

from refcheck.checkers.differences import (
    Difference,
    compare_arguments,
    get_differences,
)
from refcheck.execution.runner import execute_pair
from refcheck.models import ExecutionResult


class DifferenceTests(unittest.TestCase):
    def test_equal_numbers_with_different_types(self):
        for before, after in ((7, 7.0), (True, 1)):
            with self.subTest(before=before, after=after):
                original = ExecutionResult((), value=before)
                migrated = ExecutionResult((), value=after)
                self.assertEqual(
                    get_differences(original, migrated),
                    [
                        Difference(
                            "type",
                            ("return",),
                            type(before).__name__,
                            type(after).__name__,
                        )
                    ],
                )

    def test_nan_matches_in_returns_and_argument_snapshots(self):
        def result():
            return ExecutionResult((0.0,), (float("nan"),), value=float("nan"))

        self.assertEqual(get_differences(result(), result()), [])

    def test_nested_values_follow_the_same_type_and_nan_rules(self):
        original = ExecutionResult((), value={"rows": [(1, float("nan"))]})
        migrated = ExecutionResult((), value={"rows": [(True, float("nan"))]})
        self.assertEqual(
            get_differences(original, migrated),
            [Difference("type", ("return", "rows", 0, 0), "int", "bool")],
        )

    def test_dictionary_keys_with_equal_values_but_different_types(self):
        original = ExecutionResult((), value={1: "item"})
        migrated = ExecutionResult((), value={True: "item"})
        self.assertEqual(
            get_differences(original, migrated),
            [Difference("value", ("return",), original.value, migrated.value)],
        )

    def test_recursive_values_still_compare_the_remaining_items(self):
        left, right = [], []
        left.extend([left, 1])
        right.extend([right, 2])
        self.assertEqual(
            get_differences(
                ExecutionResult((), value=left), ExecutionResult((), value=right)
            ),
            [Difference("value", ("return", 1), 1, 2)],
        )

    def test_argument_and_return_changes_keep_their_own_paths(self):
        def original(items):
            items[0] = 1
            return 10

        def migrated(items):
            items[0] = True
            return 20

        self.assertEqual(
            get_differences(*execute_pair(original, migrated, ([0],))),
            [
                Difference("value", ("return",), 10, 20),
                Difference("type", ("arguments_after", 0, 0), "int", "bool"),
            ],
        )

    def test_exception_instead_of_return_still_checks_mutations(self):
        def original(items):
            return len(items)

        def migrated(items):
            items.clear()
            raise ValueError("empty")

        results = execute_pair(original, migrated, ([1],))
        self.assertEqual(
            get_differences(*results),
            [
                Difference("outcome", ("outcome",), "return", "exception"),
                Difference("value", ("arguments_after", 0), [1], []),
            ],
        )

    def test_exception_type_and_message_are_independent(self):
        original = ExecutionResult((), exception_type=ValueError, exception_message="a")
        migrated = ExecutionResult((), exception_type=TypeError, exception_message="b")
        self.assertEqual(
            get_differences(original, migrated),
            [
                Difference("type", ("exception",), "ValueError", "TypeError"),
                Difference("value", ("exception",), "a", "b"),
            ],
        )

    def test_unavailable_arguments_leave_known_differences_intact(self):
        original = ExecutionResult((1,), arguments_after=None, value=1)
        migrated = ExecutionResult((1,), arguments_after=(1,), value=2)
        self.assertIsNone(compare_arguments(original, migrated))
        self.assertEqual(
            get_differences(original, migrated),
            [Difference("value", ("return",), 1, 2)],
        )

    def test_misaligned_snapshots_are_not_truncated(self):
        original = ExecutionResult((1,), arguments_after=(1,))
        migrated = ExecutionResult((1,), arguments_after=())
        with self.assertRaises(ValueError):
            get_differences(original, migrated)

    def test_global_presence_is_distinct_from_a_none_value(self):
        original = ExecutionResult((), globals={"removed": None, "count": 1})
        migrated = ExecutionResult((), globals={"count": 2, "added": None})
        self.assertEqual(
            get_differences(original, migrated),
            [
                Difference("added", ("globals", "added"), None, None),
                Difference("value", ("globals", "count"), 1, 2),
                Difference("removed", ("globals", "removed"), None, None),
            ],
        )

    def test_unavailable_globals_are_distinct_from_an_empty_snapshot(self):
        original = ExecutionResult((), globals={"key": 1})
        self.assertEqual(get_differences(original, ExecutionResult(())), [])
        self.assertEqual(
            get_differences(original, ExecutionResult((), globals={})),
            [Difference("removed", ("globals", "key"), 1, None)],
        )
