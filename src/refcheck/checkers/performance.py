from collections.abc import Callable
from copy import deepcopy
from time import perf_counter
from typing import Any


def get_performance(
    func: Callable,
    inputs: tuple[Any, ...],
    num_executions: int = 1000,
) -> dict[str, float]:
    """Average elapsed seconds per call, excluding argument copying."""
    if num_executions < 1:
        raise ValueError("num_executions must be positive")
    elapsed = 0.0
    for _ in range(num_executions):
        call_args = deepcopy(inputs)
        start = perf_counter()
        func(*call_args)
        elapsed += perf_counter() - start
    return elapsed / num_executions
