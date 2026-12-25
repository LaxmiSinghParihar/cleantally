from app.services.balances import compute_balances, settle_plan


def apply(balances, plan):
    net = dict(balances)
    for debtor, creditor, cents in plan:
        assert cents > 0
        net[debtor] += cents
        net[creditor] -= cents
    return net


def test_compute_balances_nets_out():
    assert compute_balances([(2, 1, 500), (1, 2, 200), (3, 1, 100), (1, 1, 9)]) == {1: 400, 2: -300, 3: -100}


def test_plan_clears_all():
    balances = {1: 400, 2: -300, 3: -100}
    plan = settle_plan(balances)
    assert len(plan) == 2 and not any(apply(balances, plan).values())


def test_plan_is_minimal():
    # Greedy needs 4 payments here; two independent zero-sum groups need only 3.
    balances = {1: 700, 2: 500, 3: -500, 4: -400, 5: -300}
    plan = settle_plan(balances)
    assert len(plan) == 3 and not any(apply(balances, plan).values())


def test_empty():
    assert settle_plan({}) == []
