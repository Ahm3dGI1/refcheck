"""Run the same edge cases on every run with python -m benchmarks.comparison_cases."""

from refcheck.checkers.compare import compare


def double_original(value: int) -> int:
    return value * 2


def double_equivalent(value: int) -> int:
    return value + value


def double_changed(value: int) -> int:
    return value * 2 + 1


def boundary_original(value: int) -> bool:
    return value >= 0


def boundary_changed(value: int) -> bool:
    """Intentional regression at zero only."""
    return value > 0


def divide_original(value: float, divisor: float) -> float:
    return value / divisor


def divide_changed(value: float, divisor: float) -> float:
    """Intentional change: zero division returns zero instead of raising."""
    return 0.0 if divisor == 0 else value / divisor


def reject_original(value: int) -> int:
    raise ValueError("invalid value")


def reject_equivalent(value: int) -> int:
    raise ValueError("invalid value")


def reject_changed(value: int) -> int:
    raise TypeError("invalid value")


def return_error_text(value: int) -> str:
    """A normal return that must not compare equal to a raised exception."""
    return "raised ValueError: invalid value"


def nan_original(value: float) -> float:
    return float("nan")


def nan_equivalent(value: float) -> float:
    return float("nan")


def record_original(value: int) -> dict[str, int]:
    return {"value": value}


def record_changed(value: int) -> dict[str, int]:
    return {"value": value + 1}


def read_count(record: dict[str, int]) -> int:
    return record.get("count", 0)


def remove_count(record: dict[str, int]) -> int:
    """Return the same count but remove it from the caller's dictionary."""
    return record.pop("count", 0)


CASES = [
    ("equivalent", double_original, double_equivalent, [(-3,), (0,), (3,)]),
    ("changed return", double_original, double_changed, [(0,)]),
    ("boundary regression", boundary_original, boundary_changed, [(-1,), (0,), (1,)]),
    (
        "return versus exception",
        divide_original,
        divide_changed,
        [(4.0, 2.0), (4.0, 0.0)],
    ),
    ("same exception", reject_original, reject_equivalent, [(1,)]),
    ("different exception type", reject_original, reject_changed, [(1,)]),
    ("exception versus text", reject_original, return_error_text, [(1,)]),
    ("NaN equivalence", nan_original, nan_equivalent, [(0.0,)]),
    ("structured return", record_original, record_changed, [(0,)]),
    ("argument mutation", read_count, remove_count, [({},), ({"count": 0},)]),
]


def run_cases(cases):
    """Run each fixed input through the same comparison used by campaigns."""
    for label, original, migrated, examples in cases:
        print(f"\n{label}")
        for inputs in examples:
            result = compare(original, migrated, inputs)
            if result.return_diff:
                status = "DIFFERENT (outcome)"
            elif result.mutation_diff:
                status = "DIFFERENT (arguments)"
            elif result.mutation_diff is None:
                status = "INCOMPLETE"
            else:
                status = "MATCH"
                before = result.execution_Result_original.value
                after = result.execution_Result_migrated.value
                if type(before) is not type(after):
                    status += f" (equal values, {type(before).__name__} vs {type(after).__name__})"
            print(f"  {inputs!r}  {status}")


if __name__ == "__main__":
    run_cases(CASES)
