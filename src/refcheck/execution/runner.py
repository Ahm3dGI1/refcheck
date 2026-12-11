import inspect
from collections.abc import Callable
from copy import deepcopy
from typing import Any

from refcheck.models import ExecutionResult


def _execute(func: Callable, args: tuple[Any, ...]) -> ExecutionResult:
    # Setup failures must not be mistaken for target-function failures.
    call_args = deepcopy(args)
    starting_args = deepcopy(call_args)
    try:
        value = func(*call_args)
    except Exception as error:  # noqa: BLE001 -- Capture arbitrary target-function failures as observations.
        return ExecutionResult(
            starting_args,
            arguments_after=deepcopy(call_args),
            exception_type=type(error),
            exception_message=str(error),
        )
    return ExecutionResult(
        starting_args, arguments_after=deepcopy(call_args), value=deepcopy(value)
    )


def execute_pair(
    original_func: Callable,
    migrated_func: Callable,
    inputs: tuple[Any, ...],
) -> tuple[ExecutionResult, ExecutionResult]:
    """Execute both functions with independent copies of the same inputs."""

    inspect.signature(original_func).bind(*inputs)
    inspect.signature(migrated_func).bind(*inputs)

    return (
        _execute(original_func, inputs),
        _execute(migrated_func, inputs),
    )
