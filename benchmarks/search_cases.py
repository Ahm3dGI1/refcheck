"""Function pairs from the concrete and symbolic search pilot."""


def delivery_original(total: int, credit: int) -> int:
    if credit < 0 or credit > total:
        raise ValueError("invalid credit")
    return 0 if total - credit >= 12_475 else 499


def delivery_migrated(total: int, credit: int) -> int:
    if credit < 0 or credit > total:
        raise ValueError("invalid credit")
    return 0 if total - credit > 12_475 else 499


def stock_original(stock: int, orders: list[int]) -> int:
    if stock < 0 or any(q < 0 for q in orders):
        raise ValueError("invalid quantity")
    if sum(orders) > stock:
        raise ValueError("insufficient stock")
    remaining = stock - sum(orders)
    orders.clear()
    return remaining


def stock_migrated(stock: int, orders: list[int]) -> int:
    if stock < 0 or any(q < 0 for q in orders):
        raise ValueError("invalid quantity")
    # A later order can fail after earlier ones have already been removed.
    while orders:
        if orders[0] > stock:
            raise ValueError("insufficient stock")
        stock -= orders.pop(0)
    return stock


def label_original(name: str) -> str:
    return name.strip().lower()


def label_migrated(name: str) -> str:
    return name.strip().casefold()


def unique_original(ids: list[int]) -> list[int]:
    result = []
    for item in ids:
        if item not in result:
            result.append(item)
    return result


def unique_migrated(ids: list[int]) -> list[int]:
    return list(dict.fromkeys(ids))


CASES = [
    (
        "delivery fee after credit",
        delivery_original,
        delivery_migrated,
        [(12_500, 24), (12_500, 25), (12_500, 26), (12_475, 0), (1, 2)],
    ),
    (
        "partial stock allocation on failure",
        stock_original,
        stock_migrated,
        [(4, [2, 2]), (3, [2, 2]), (1, [2]), (0, [0, 1]), (2, [1, -1])],
    ),
    (
        "Unicode case folding",
        label_original,
        label_migrated,
        [(" RefCheck ",), ("Straße",), ("µ",)],
    ),
    (
        "stable deduplication",
        unique_original,
        unique_migrated,
        [([],), ([3, 5, 3],), ([-1, 0, -1, 2, 0],)],
    ),
]
