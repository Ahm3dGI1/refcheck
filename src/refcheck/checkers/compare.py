from collections.abc import Callable
from typing import Any

from refcheck.checkers.performance import get_performance
from refcheck.execution.runner import execute_pair
from refcheck.models import ComparisonResults, ExecutionResult
from refcheck.value_comparison import values_differ


def _outcomes_differ(original: ExecutionResult, migrated: ExecutionResult) -> bool:
    if original.exception_type is not None or migrated.exception_type is not None:
        return (
            original.exception_type is not migrated.exception_type
            or original.exception_message != migrated.exception_message
        )
    return values_differ(original.value, migrated.value)


def compare(
    original_func: Callable,
    migrated_func: Callable,
    inputs: tuple[Any, ...],
) -> ComparisonResults:
    """Compare both functions on one tuple of positional arguments.

    Each function receives its own copy. The result reports differences in
    return values, raised exceptions, and the final argument values.
    """
    original, migrated = execute_pair(
        original_func,
        migrated_func,
        inputs,
    )

    return ComparisonResults(
        execution_Result_original=original,
        execution_Result_migrated=migrated,
        return_diff=_outcomes_differ(original, migrated),
        performance_original=None,
        performance_migrated=None,
    )


def compare_with_performance(
    original_func: Callable,
    migrated_func: Callable,
    inputs: tuple[Any, ...],
    *,
    num_executions: int = 1000,
) -> dict[str, ComparisonResults]:
    """Compare outcomes and average timings; exception cases are not timed."""
    if num_executions < 1:
        raise ValueError("num_executions must be positive")
    results = execute_pair(original_func, migrated_func, inputs)
    comparison_results = {}
    for case_name, (original, migrated) in results.items():
        original_time = None
        migrated_time = None
        if original.exception_type is None and migrated.exception_type is None:
            cases = {case_name: list(original.arguments)}
            original_time = get_performance(original_func, cases, num_executions)[
                case_name
            ]
            migrated_time = get_performance(migrated_func, cases, num_executions)[
                case_name
            ]
        comparison_results[case_name] = ComparisonResults(
            execution_Result_original=original,
            execution_Result_migrated=migrated,
            return_diff=_outcomes_differ(original, migrated),
            performance_original=original_time,
            performance_migrated=migrated_time,
        )
    return comparison_results
