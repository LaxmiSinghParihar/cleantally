from conftest import make_client, make_group

EXPENSE = {"description": "Dinner", "amount": "30.00", "paid_by": "1", "split_type": "equal",
           "participants": ["1", "2"]}


def post(client, url, data=None):
    return client.post(url, data=data, follow_redirects=True).data


def test_add_settle_and_notify(app, alice, bob):
    make_group(app, alice, bob)
    assert b"Expense added" in post(alice, "/groups/1/expenses", EXPENSE)
    assert b"Bob pays Alice <strong>15.00" in bob.get("/groups/1/settle-up").data
    assert b'class="badge">1<' in bob.get("/").data
    assert b"Settled." in post(bob, "/shares/2/settle")
    assert b"already settled" in post(bob, "/shares/2/settle")
    page = alice.get("/notifications/").data
    assert b"You got 15.00" in page and b"Bob paid you for Dinner. Everyone has paid you." in page
    assert b"Everyone is settled up" in alice.get("/groups/1/settle-up").data
    assert b"(0 unread)" in post(bob, "/notifications/read-all")
    assert b"You paid 15.00" in bob.get("/notifications/").data


def test_percentage_and_exact_errors(app, alice, bob):
    make_group(app, alice, bob)
    bad = {**EXPENSE, "split_type": "percentage", "value_1": "50", "value_2": "40"}
    assert b"total exactly 100" in post(alice, "/groups/1/expenses", bad)
    bad = {**EXPENSE, "split_type": "exact", "value_1": "10", "value_2": "10"}
    assert b"must total 30.00" in post(alice, "/groups/1/expenses", bad)
    assert b"must be a group member" in post(alice, "/groups/1/expenses", {**EXPENSE, "participants": ["1", "99"]})
    assert b"No expenses yet" in alice.get("/groups/1").data


def test_membership_and_access(app, alice, bob):
    code = make_group(app, alice)
    for url in ["/groups/1", "/groups/1/settle-up"]:
        assert bob.get(url).status_code == 403
    assert bob.post("/groups/1/expenses", data=EXPENSE).status_code == 403
    assert bob.post("/groups/1/leave").status_code == 403
    post(bob, "/groups/join", {"code": code})
    assert b"already a member" in post(bob, "/groups/join", {"code": code})


def test_personal_expense_is_private(app, alice, bob):
    data = {"other": "BOB", "description": "Coffee", "amount": "5.01", "paid_by": "me", "split_type": "equal"}
    assert b"Expense added" in post(alice, "/personal/", data)
    assert b"Coffee" in bob.get("/personal/").data
    carol = make_client(app, "carol")
    assert b"Coffee" not in carol.get("/personal/").data
    assert carol.post("/shares/2/settle").status_code == 403
    assert carol.post("/notifications/1/read").status_code == 404
    assert b"Settled." in post(bob, "/shares/2/settle")
    assert b"another registered user" in post(alice, "/personal/", {**data, "other": "alice"})
