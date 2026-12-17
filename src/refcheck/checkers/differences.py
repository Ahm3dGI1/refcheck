from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from refcheck.models import ExecutionResult
from refcheck.value_comparison import values_differ

DifferencePath = tuple[str | int, ...]


@dataclass(frozen=True)
class Difference:
    """One observed change and its location within an execution result."""

    kind: str
    path: DifferencePath
    original: Any
    migrated: Any


def get_differences(
    original: ExecutionResult, migrated: ExecutionResult
) -> list[Difference]:
    """Collect known differences. Unavailable snapshots don't establish a match."""
    differences = compare_outcomes(original, migrated)
    differences.extend(compare_arguments(original, migrated) or [])
    differences.extend(compare_globals(original, migrated) or [])
    return differences


def _type_name(cls: type) -> str:
    if cls.__module__ == "builtins":
        return cls.__name__
    return f"{cls.__module__}.{cls.__qualname__}"


def compare_exceptions(
    original: ExecutionResult, migrated: ExecutionResult
) -> list[Difference]:
    if original.exception_type is None or migrated.exception_type is None:
        raise ValueError("Both executions must have raised an exception")

    differences: list[Difference] = []

    if original.exception_type is not migrated.exception_type:
        differences.append(
            Difference(
                kind="type",
                path=("exception",),
                original=_type_name(original.exception_type),
                migrated=_type_name(migrated.exception_type),
            )
        )

    if original.exception_message != migrated.exception_message:
        differences.append(
            Difference(
                kind="value",
                path=("exception",),
                original=original.exception_message,
                migrated=migrated.exception_message,
            )
        )

    return differences


def _typed_keys(mapping: dict) -> set[tuple[type, Any]]:
    # Python otherwise treats 1, True and 1.0 as interchangeable dictionary keys.
    return {(type(key), key) for key in mapping}


def compare_values(
    original: Any, migrated: Any, path: DifferencePath
) -> list[Difference]:
    """Compare nested values at their paths, reporting shape changes at the parent."""
    differences: list[Difference] = []
    active: set[tuple[int, int]] = set()

    def visit(left: Any, right: Any, location: DifferencePath) -> None:
        keys: Iterable[str | int] | None = None
        if type(left) is not type(right):
            differences.append(
                Difference(
                    "type", location, _type_name(type(left)), _type_name(type(right))
                )
            )
        elif type(left) in (list, tuple):
            if len(left) != len(right):
                differences.append(Difference("value", location, left, right))
                return
            keys = range(len(left))
        elif type(left) is dict:
            if _typed_keys(left) != _typed_keys(right):
                differences.append(Difference("value", location, left, right))
                return
            if all(type(key) in (str, int) for key in left):
                keys = left.keys()

        if keys is not None:
            # A container can refer to itself. Revisit shared siblings at each path.
            pair = (id(left), id(right))
            if pair in active:
                return
            active.add(pair)
            for key in keys:
                visit(left[key], right[key], (*location, key))
            active.remove(pair)
            return

        if values_differ(left, right):
            differences.append(Difference("value", location, left, right))

    visit(original, migrated, path)
    return differences


def compare_outcomes(
    original: ExecutionResult, migrated: ExecutionResult
) -> list[Difference]:
    original_raised = original.exception_type is not None
    migrated_raised = migrated.exception_type is not None

    if original_raised != migrated_raised:
        return [
            Difference(
                kind="outcome",
                path=("outcome",),
                original="exception" if original_raised else "return",
                migrated="exception" if migrated_raised else "return",
            )
        ]

    if original_raised:
        return compare_exceptions(original, migrated)

    return compare_values(
        original.value,
        migrated.value,
        path=("return",),
    )


def compare_arguments(
    original: ExecutionResult, migrated: ExecutionResult
) -> list[Difference] | None:
    """Compare final argument values by position, or return None if unavailable."""
    if original.arguments_after is None or migrated.arguments_after is None:
        return None

    differences: list[Difference] = []

    for index, (original_arg, migrated_arg) in enumerate(
        zip(original.arguments_after, migrated.arguments_after, strict=True)
    ):
        differences.extend(
            compare_values(
                original_arg,
                migrated_arg,
                path=("arguments_after", index),
            )
        )

    return differences


def compare_globals(
    original: ExecutionResult, migrated: ExecutionResult
) -> list[Difference] | None:
    """Compare explicitly supplied global snapshots in a stable order."""
    left, right = original.globals, migrated.globals
    if left is None or right is None:
        return None

    differences: list[Difference] = []
    for key in sorted(left.keys() | right.keys()):
        path = ("globals", key)
        if key not in left:
            differences.append(Difference("added", path, None, right[key]))
        elif key not in right:
            differences.append(Difference("removed", path, left[key], None))
        else:
            differences.extend(compare_values(left[key], right[key], path))

    return differences
