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


def test_only_owner_manages_names(app, alice, bob):
    make_group(app, alice, bob)
    assert bob.post("/groups/1/people", data={"name": "X"}).status_code == 403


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
    assert bob.post("/shares/2/undo").status_code == 403
    assert b"unpaid again" in post(alice, "/shares/2/undo")
    assert shares(app)[2] == (7500, 0)


def test_public_bill_link(app, alice, bob):
    make_group(app, alice, bob)
    post(alice, "/groups/1/expenses", BILL)
    assert bob.post("/expenses/1/share").status_code == 403
    post(alice, "/expenses/1/share")
    with app.app_context():
        token = models.expense_by_id(1)["share_token"]
    page = app.test_client().get(f"/bill/{token}")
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
