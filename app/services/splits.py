"""Pure money parsing, formatting and split strategies. All money is integer cents."""
from decimal import Decimal, InvalidOperation

MAX_CENTS = 100_000_000_00


def _decimal(text: str) -> Decimal:
    """Parse a finite, non-negative number with at most 2 decimals, else raise ValueError."""
    try:
        value = Decimal((text or "").strip())
    except InvalidOperation:
        raise ValueError(f"'{text}' is not a valid number.") from None
    if not value.is_finite() or value < 0 or value > MAX_CENTS:
        raise ValueError("Numbers must be zero or positive and reasonably sized.")
    if value * 100 != int(value * 100):
        raise ValueError("Use at most 2 decimal places.")
    return value


def parse_money(text: str) -> int:
    """Convert user input such as '12.50' to cents."""
    cents = int(_decimal(text) * 100)
    if cents > MAX_CENTS:
        raise ValueError("Amount is too large.")
    return cents


def format_money(cents: int) -> str:
    """Convert cents to a display string."""
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100:,}.{abs(cents) % 100:02d}"


def _check(total: int, count: int) -> None:
    """Reject a non-positive total or an empty participant list."""
    if total <= 0:
        raise ValueError("Amount must be positive.")
    if count == 0:
        raise ValueError("Choose at least one participant.")


def _spread(total: int, shares: list[int]) -> list[int]:
    """Give leftover cents, one each, to the first participants."""
    leftover = total - sum(shares)
    return [share + (1 if i < leftover else 0) for i, share in enumerate(shares)]


def split_equal(total: int, count: int) -> list[int]:
    """Split cents equally between count participants."""
    _check(total, count)
    return _spread(total, [total // count] * count)


def split_percentage(total: int, percents: list[str]) -> list[int]:
    """Split cents by percentages that must total exactly 100."""
    _check(total, len(percents))
    values = [_decimal(p) for p in percents]
    if sum(values) != 100:
        raise ValueError(f"Percentages must total exactly 100 (got {sum(values)}).")
    shares = [total * int(v * 100) // 10_000 for v in values]
    # Leftover cents go to the first participants with a non-zero percentage.
    leftover = total - sum(shares)
    for i, value in enumerate(values):
        if leftover and value:
            shares[i] += 1
            leftover -= 1
    return shares


def split_exact(total: int, amounts: list[str]) -> list[int]:
    """Use the given amounts, which must total the expense amount."""
    _check(total, len(amounts))
    shares = [parse_money(a) for a in amounts]
    if sum(shares) != total:
        raise ValueError(
            f"Exact amounts must total {format_money(total)} (got {format_money(sum(shares))})."
        )
    return shares


def split(split_type: str, total: int, values: list[str]) -> list[int]:
    """Dispatch to a strategy. values has one entry per participant (ignored for equal)."""
    if split_type == "equal":
        return split_equal(total, len(values))
    if split_type == "percentage":
        return split_percentage(total, values)
    if split_type == "exact":
        return split_exact(total, values)
    raise ValueError("Unknown split type.")
