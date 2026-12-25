from conftest import make_group

from app import models


def is_member(app, user):
    with app.app_context():
        return models.is_member(1, user)


def test_leave_without_debts(app, alice, bob):
    make_group(app, alice, bob)
    bob.post("/groups/1/leave")
    assert not is_member(app, 2)


def test_blocked_until_settled(app, alice, bob):
    make_group(app, alice, bob)
    alice.post("/groups/1/expenses", data={"description": "Taxi", "amount": "10", "paid_by": "1",
                                           "split_type": "equal", "participants": ["1", "2"]})
    for client, user in ((bob, 2), (alice, 1)):  # debtor and creditor are both blocked
        page = client.post("/groups/1/leave", follow_redirects=True)
        assert b"leave this group yet" in page.data and is_member(app, user)
    bob.post("/shares/2/settle")
    bob.post("/groups/1/leave")
    assert not is_member(app, 2)
