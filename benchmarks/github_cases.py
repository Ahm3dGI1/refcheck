"""Reduced before/after pairs. See benchmarks/README.md for sources and scope."""

from decimal import ROUND_HALF_UP, Decimal, localcontext
from itertools import islice, tee
from string import ascii_letters, digits


def _rounded(value: float, places: int) -> Decimal:
    # Bound precision even when the input generator supplies an enormous integer.
    number = Decimal(str(value))
    if not number.is_finite() or abs(places) > 6:
        raise ValueError("expected a finite number and at most six decimal places")
    if places < 0 and number == number.to_integral_value():
        places = 0
    with localcontext() as context:
        context.prec = 320  # Enough for any finite float plus six decimal places.
        unit = Decimal(1).scaleb(-abs(places))
        return number.quantize(unit, rounding=ROUND_HALF_UP)


def floatformat_original(value: float, places: int) -> str:
    return format(_rounded(value, places), "f")


def floatformat_migrated(value: float, places: int) -> str:
    rounded = _rounded(value, places)
    return format(rounded.copy_abs() if rounded.is_zero() else rounded, "f")


def grouped_original(value: int) -> int:
    """A grouped median with just one observation used to return the item."""
    return value


def grouped_migrated(value: int) -> float:
    return float(value)


def wrap_original(prefix: str, word: str, width: int) -> str:
    """Return the first line when adding a word after a single space."""
    if width < 1:
        raise ValueError("width must be positive")
    if len(prefix) >= width:
        return prefix[:width]
    room = width - len(prefix) - 1
    if len(word) > width:
        # A zero-length chunk leaves a trailing space on the first line.
        return prefix + " " + word[:room]
    if word and len(word) <= room:
        return prefix + " " + word
    return prefix


def wrap_migrated(prefix: str, word: str, width: int) -> str:
    if len(prefix) + 1 == width:
        return prefix
    return wrap_original(prefix, word, width)


_TOKEN = frozenset(ascii_letters + digits + "!#$%&'*+-.^_`|~")


def quote_original(value: str) -> str:
    if all(ch in _TOKEN for ch in value):
        return value
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def quote_migrated(value: str) -> str:
    return quote_original(value) if value else '""'


def _walk_groups(groups: list[list[int]]) -> list[tuple[int, ...]]:
    # Advance one group at a time, retaining the last item of previous groups.
    current = [group[0] for group in groups]
    result = [tuple(current)]
    for index, group in enumerate(groups):
        for value in group[1:]:
            current[index] = value
            result.append(tuple(current))
    return result


def partial_product_original(
    groups: list[list[int]],
) -> list[int] | list[tuple[int, ...]]:
    if not groups:
        return []
    if len(groups) == 1:
        return groups[0].copy()
    if not all(groups):
        raise ValueError("iterable must have at least one value.")
    return _walk_groups(groups)


def partial_product_migrated(groups: list[list[int]]) -> list[tuple[int, ...]]:
    if not all(groups):
        return []
    return _walk_groups(groups)


def exactly_n_original(flags: list[bool], n: int) -> bool:
    matches = filter(bool, flags)
    return len(list(islice(matches, n + 1))) == n


def exactly_n_migrated(flags: list[bool], n: int) -> bool:
    return n >= 0 and exactly_n_original(flags, n)


def unique_everseen_original(rows: list[list[int]]) -> list[list[int]]:
    """The unhashable-item path with the default identity key."""
    items, keys = tee(rows)
    result = []
    for row, key in zip(items, keys):
        if key not in result:
            result.append(row)
    return result


def unique_everseen_migrated(rows: list[list[int]]) -> list[list[int]]:
    result = []
    for row in rows:
        if row not in result:
            result.append(row)
    return result


CASES = [
    (
        "Django / rounded negative zero",
        floatformat_original,
        floatformat_migrated,
        [(-0.01, -1), (-0.001, 2), (-0.499, 0), (-0.5, 0), (0.25, 2)],
    ),
    (
        "CPython / single-item grouped median",
        grouped_original,
        grouped_migrated,
        [(7,), (2**53,), (2**53 + 1,), (-10_000_000_000_000_001,)],
    ),
    (
        "CPython / wrapping a long word",
        wrap_original,
        wrap_migrated,
        [("Did you say", "supercalifragilistic", width) for width in (11, 12, 13)],
    ),
    (
        "Werkzeug / empty header value",
        quote_original,
        quote_migrated,
        [("",), ("token",), ("two words",), ('a"b',)],
    ),
    (
        "more-itertools / partial product",
        partial_product_original,
        partial_product_migrated,
        [([],), ([[]],), ([[1, 2]],), ([[1], []],), ([[1, 2], [3, 4], [5]],)],
    ),
    (
        "more-itertools / exact count",
        exactly_n_original,
        exactly_n_migrated,
        [([True], -10), ([], -2), ([], -1), ([], 0), ([False, True], 1)],
    ),
    (
        "more-itertools / stable deduplication of nested lists",
        unique_everseen_original,
        unique_everseen_migrated,
        [([],), ([[1], [2], [1]],), ([[], [1], [], [1]],)],
    ),
]
