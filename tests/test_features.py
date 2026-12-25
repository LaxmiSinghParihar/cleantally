"""Editing, email login, added names, invite and bill links, database upgrade."""
import sqlite3

from conftest import login, make_group, signup

from app import create_app, models

BILL = {"description": "Dinner", "amount": "30", "paid_by": "1", "split_type": "equal",
        "participants": ["1", "2"]}


def post(client, url, data=None):
    return client.post(url, data=data, follow_redirects=True).data


def shares(app, expense=1):
    with app.app_context():
        return {s["user_id"]: (s["share_cents"], s["settled"]) for s in models.shares_for(expense)}


def test_login_with_email(app):
    client = app.test_client()
    signup(client, "alice")
    assert b"Logout" in login(client, "ALICE@Example.com").data


def test_owner_adds_names_and_settles_for_them(app, alice):
    make_group(app, alice)
    assert b"Person added" in post(alice, "/groups/1/people", {"name": "Sagar"})
    assert b"already in this group" in post(alice, "/groups/1/people", {"name": "sagar"})
    post(alice, "/groups/1/expenses", {**BILL, "split_type": "exact", "value_1": "10", "value_2": "20"})
    assert b"Sagar owes Alice" in alice.get("/groups/1").data
    assert b"unsettled" in post(alice, "/groups/1/people/2/remove")
    assert b"Settled." in post(alice, "/shares/2/settle")
    assert b"Person removed" in post(alice, "/groups/1/people/2/remove")
    with app.app_context():
        guest = models.user_by_id(2)
        assert models.login_user(guest["user_id"]) is None
        assert models.login_user(guest["email"]) is None


def test_any_member_adds_names_on_a_bill(app, alice, bob):
    make_group(app, alice, bob)
    bill = {**BILL, "paid_by": "2", "participants": ["2"], "split_type": "exact", "value_2": "10",
            "new_name": ["Sagar", "Ria"], "new_value": ["15", "5"]}
    assert b"Expense added" in post(bob, "/groups/1/expenses", bill)
    assert shares(app) == {2: (1000, 1), 3: (1500, 0), 4: (500, 0)}
    page = alice.get("/groups/1").data
    assert b"Sagar owes Bob" in page and b'class="metric">30.00' in page
    bad = {**bill, "new_name": ["Zed", "sagar"]}
    assert b"already in this group" in post(bob, "/groups/1/expenses", bad)
    assert b"Zed" not in alice.get("/groups/1").data
    assert b"Settled." in post(bob, "/shares/2/settle")


def test_joining_changes_nothing_unless_a_name_is_claimed(app, alice):
    code = make_group(app, alice)
    post(alice, "/groups/1/expenses", {**BILL, "participants": ["1"], "new_name": "Sagar", "new_value": ""})
    newcomer, sagar = app.test_client(), app.test_client()
    for client, name in ((newcomer, "carol"), (sagar, "sagarg")):
        signup(client, name)
        login(client, name)
    assert b"Is one of these names you?" in post(newcomer, "/groups/join", {"code": code})
    post(newcomer, f"/join/{code}", {"claim": ""})
    assert shares(app) == {1: (1500, 1), 2: (1500, 0)}
    assert b"Dinner" in newcomer.get("/groups/1").data
    assert newcomer.post("/shares/2/settle").status_code == 403
    post(sagar, f"/join/{code}", {"claim": "2"})
    with app.app_context():
        ids = {m["display_name"]: m["id"] for m in models.members(1)}
    assert "Sagar" not in ids
    assert shares(app)[ids["Sagarg"]] == (1500, 0)
    assert b"I&#39;ve paid" in sagar.get("/groups/1").data
    assert b"Settled." in post(sagar, "/shares/2/settle")


def test_invite_link_through_login(app, alice):
    code = make_group(app, alice)
    client = app.test_client()
    signup(client, "carol")
    assert client.get(f"/join/{code}").headers["Location"].endswith("/login")
    assert b"Join group" in login(client, "carol").data
    assert b"You joined" in post(client, f"/join/{code}")


def test_edit_then_lock_and_undo(app, alice, bob):
    make_group(app, alice, bob)
    post(alice, "/groups/1/expenses", BILL)
    assert bob.get("/expenses/1/edit").status_code == 403
    edited = {**BILL, "amount": "100", "split_type": "percentage", "value_1": "25", "value_2": "75"}
    assert b"Expense updated" in post(alice, "/expenses/1/edit", edited)
    assert shares(app) == {1: (2500, 1), 2: (7500, 0)}
    assert b'value="75"' in alice.get("/expenses/1/edit").data
    assert b"total exactly 100" in post(alice, "/expenses/1/edit", {**edited, "value_2": "70"})
    post(bob, "/shares/2/settle")  # share ids survive an edit
    post(alice, "/expenses/1/edit", {"description": "Lunch", "amount": "1"})
    assert shares(app) == {1: (2500, 1), 2: (7500, 1)}
    assert b"unpaid again" in post(bob, "/shares/2/undo")  # debtor fixes own mistake
    assert shares(app)[2] == (7500, 0)


def test_public_bill_link(app, alice, bob):
    make_group(app, alice, bob)
    post(alice, "/groups/1/expenses", BILL)
    assert bob.post("/expenses/1/share").status_code == 403
    post(alice, "/expenses/1/share")
    with app.app_context():
        token = models.expense_by_id(1)["share_token"]
    page = app.test_client().get(f"/bill/{token}")
    assert page.mimetype == "text/html"  # not shown as source code
    assert b"Dinner" in page.data and b"example.com" not in page.data and b"@bob" not in page.data
    post(alice, "/expenses/1/share?stop=1")
    assert app.test_client().get(f"/bill/{token}").status_code == 404


def test_old_database_is_upgraded(tmp_path):
    path = str(tmp_path / "old.db")
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, user_id TEXT UNIQUE, display_name TEXT,
                            email TEXT UNIQUE, password_hash TEXT);
        CREATE TABLE groups (id INTEGER PRIMARY KEY, name TEXT, invite_code TEXT UNIQUE);
        CREATE TABLE group_members (group_id INTEGER, user_id INTEGER, PRIMARY KEY (group_id, user_id));
        INSERT INTO users VALUES (1, 'laxmi', 'laxmi', 'l@example.com', 'x');
        INSERT INTO groups VALUES (1, 'Old', 'abc');
        INSERT INTO group_members VALUES (1, 1);
    """)
    db.close()
    config = {"SECRET_KEY": "t", "DATABASE_PATH": path}
    create_app(config)
    app = create_app(config)  # running the upgrade twice is harmless
    with app.app_context():
        assert models.group_by_id(1)["owner_id"] == 1


def test_notifications_are_personal(app, alice, bob):
    make_group(app, alice, bob)
    start = bob.get("/notifications/latest").get_json()
    assert start["items"] == []
    post(alice, "/groups/1/expenses", BILL)
    new = bob.get(f"/notifications/latest?after={start['last']}").get_json()["items"]
    assert [n["title"] for n in new] == ["New expense: Trip"]
    assert new[0]["message"] == "Alice paid 30.00 for Dinner. You owe Alice 15.00."
    mine = alice.get("/notifications/").data
    assert b"You paid 30.00 for Dinner. You get back 15.00." in mine
    assert b"New group: Trip" in mine and b"Bob joined." in mine
    assert b"Alice paid 30.00" not in mine  # each person only sees their own wording


def test_dashboard_covers_groups_and_one_on_one(app, alice, bob):
    make_group(app, alice, bob)
    post(alice, "/groups/1/expenses", BILL)
    post(bob, "/personal/", {"other": "alice", "description": "Coffee", "amount": "8",
                             "paid_by": "me", "split_type": "equal"})
    home = alice.get("/").data
    assert b"+11.00" in home and b"Dinner, Trip" in home and b"Coffee, one-on-one" in home
    assert b"Spending by group" in home
    assert b"Trip" in alice.get("/groups").data
    assert app.test_client().get("/groups").headers["Location"].endswith("/login")


def test_owing_and_owed_are_not_netted(app, alice, bob):
    make_group(app, alice, bob)
    post(alice, "/groups/1/expenses", BILL)  # bob owes 15
    post(bob, "/groups/1/expenses", {**BILL, "amount": "70", "paid_by": "2"})  # alice owes 35
    page = bob.get("/groups").data
    assert b"You owe 15.00" in page and b"You get 35.00" in page
    assert b"+20.00" in bob.get("/").data
