from conftest import login, signup

from app import models


def test_signup_and_login_case_insensitive(app):
    client = app.test_client()
    assert b"Account created" in signup(client, "Alice_1", email="a@example.com").data
    assert b"Your money with friends" in login(client, "ALICE_1").data  # lands on Home
    with app.app_context():
        user = models.user_by_user_id("alice_1")
    assert "password123" not in user["password_hash"]


def test_duplicate_user_id_and_email(app):
    client = app.test_client()
    signup(client, "alice")
    assert b"user ID is already taken" in signup(client, "ALICE", email="x@example.com").data
    assert b"email is already registered" in signup(client, "bob", email="ALICE@example.com").data


def test_invalid_user_id_and_short_password(app):
    client = app.test_client()
    for bad in ["ab", "a" * 21, "has space", "é_user", "\u212Aelvin"]:
        assert b"User ID must be" in signup(client, bad, email="z@example.com").data
    page = signup(client, "carol", password="short12", confirm_password="short12")
    assert b"at least 8 characters" in page.data


def test_wrong_credentials_give_same_error(app):
    client = app.test_client()
    signup(client, "alice")
    for user_id, password in [("alice", "wrongpass1"), ("nobody", "password123")]:
        assert b"Invalid user ID or password" in login(client, user_id, password).data


def test_logout_and_login_required(alice):
    alice.get("/logout")
    assert b"Split the trip" in alice.get("/").data  # public home page, no data
    for url in ["/personal/", "/notifications/", "/groups/1", "/groups/1/settle-up"]:
        assert alice.get(url).headers["Location"].endswith("/login")


def test_csrf_enforced(app):
    app.config["CSRF_ENABLED"] = True
    assert app.test_client().post("/login", data={}).status_code == 400
