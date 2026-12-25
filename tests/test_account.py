"""Consent, policy pages and control over personal data."""
from conftest import login, make_group, signup

from app import models

BILL = {"description": "Dinner", "amount": "30", "paid_by": "1", "split_type": "equal",
        "participants": ["1", "2"]}


def test_signup_needs_consent(app):
    client = app.test_client()
    assert b"Please accept the Terms" in signup(client, "carol", agree="").data
    signup(client, "carol")
    with app.app_context():
        assert models.user_by_user_id("carol")["terms_accepted_at"]


def test_policies_are_public(app):
    for url, text in [("/privacy", b"Privacy Policy"), ("/terms", b"Terms of Service"),
                      ("/cookies", b"Cookie Policy")]:
        assert text in app.test_client().get(url).data
    assert b"privacy@example.com" in app.test_client().get("/privacy").data


def test_edit_export_and_delete(app, alice, bob):
    make_group(app, alice, bob)
    alice.post("/groups/1/expenses", data=BILL)
    alice.post("/account", data={"display_name": "Ally", "email": "ally@example.com"})
    data = alice.get("/account/export").get_json()
    assert data["profile"]["display_name"] == "Ally" and data["expenses"][0]["total"] == "30.00"
    assert "password_hash" not in str(data)

    alice.post("/account/delete", data={"password": "wrong"})
    assert alice.get("/account").status_code == 200
    alice.post("/account/delete", data={"password": "password123"})
    assert alice.get("/account").status_code == 302
    assert b"Invalid user ID or password" in login(app.test_client(), "alice").data
    with app.app_context():
        gone = models.user_by_id(1)
        assert gone["display_name"] == "Deleted user" and "ally" not in gone["email"]
        assert models.group_by_id(1)["owner_id"] == 2
    for url in ["/", "/groups", "/groups/1", "/groups/1/settle-up", "/expenses/1/edit"]:
        assert bob.get(url).status_code == 200, url
    assert b"Deleted user" in bob.get("/groups/1/settle-up").data
    bob.post("/shares/2/settle")
    assert b"Everyone is settled up" in bob.get("/groups/1/settle-up").data
