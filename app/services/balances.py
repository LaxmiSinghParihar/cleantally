"""Pure balance and settle-up logic. All money is integer cents."""
from collections.abc import Iterable

EXACT_LIMIT = 16


def compute_balances(debts: Iterable[tuple[int, int, int]]) -> dict[int, int]:
    """Net unsettled (debtor, creditor, cents) rows. Positive means the user is owed money."""
    net: dict[int, int] = {}
    for debtor, creditor, cents in debts:
        if debtor != creditor:
            net[debtor] = net.get(debtor, 0) - cents
            net[creditor] = net.get(creditor, 0) + cents
    return {user: value for user, value in net.items() if value}


def _greedy(items: list[tuple[int, int]]) -> list[tuple[int, int, int]]:
    """Clear (user, cents) balances by repeatedly matching the largest debtor and creditor."""
    net = dict(items)
    plan = []
    while any(net.values()):
        debtor, creditor = min(net, key=net.get), max(net, key=net.get)
        cents = min(-net[debtor], net[creditor])
        plan.append((debtor, creditor, cents))
        net[debtor] += cents
        net[creditor] -= cents
    return plan


def settle_plan(balances: dict[int, int]) -> list[tuple[int, int, int]]:
    """Return the fewest (debtor, creditor, cents) payments that clear all balances.

    The minimum is (people - number of independent zero-sum subgroups), found with a
    bitmask search. Above EXACT_LIMIT people it falls back to the greedy method.
    """
    items = sorted((u, c) for u, c in balances.items() if c)
    if sum(c for _, c in items):
        raise ValueError("Balances must sum to zero.")
    n = len(items)
    if n > EXACT_LIMIT:
        return _greedy(items)
    total, best, last = [0] * (1 << n), [0] * (1 << n), [0] * (1 << n)
    for mask in range(1, 1 << n):
        low = mask & -mask
        total[mask] = total[mask ^ low] + items[low.bit_length() - 1][1]
        last[mask] = max((i for i in range(n) if mask >> i & 1), key=lambda i: best[mask ^ (1 << i)])
        best[mask] = best[mask ^ (1 << last[mask])] + (total[mask] == 0)
    plan, group, mask = [], [], (1 << n) - 1
    while mask:
        group.append(items[last[mask]])
        mask ^= 1 << last[mask]
        if total[mask] == 0:
            plan += _greedy(group)
            group = []
    return plan


def trip_summary(bills: Iterable[tuple]) -> tuple[int, list[dict]]:
    """Total cents and each person's paid, share and still-open balance.

    bills are (expense, shares) pairs. A positive balance means the person is owed money.
    """
    total, people, debts = 0, {}, []

    def row(user: int, name: str) -> dict:
        return people.setdefault(user, {"name": name, "paid": 0, "share": 0, "balance": 0})

    for expense, shares in bills:
        total += expense["amount_cents"]
        row(expense["paid_by"], expense["payer"])["paid"] += expense["amount_cents"]
        for share in shares:
            row(share["user_id"], share["display_name"])["share"] += share["share_cents"]
            if not share["settled"]:
                debts.append((share["user_id"], expense["paid_by"], share["share_cents"]))
    for user, cents in compute_balances(debts).items():
        people[user]["balance"] = cents
    return total, list(people.values())
