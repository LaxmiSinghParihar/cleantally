"""Group membership rules."""
import secrets

from .. import models
from ..db import get_db
from .splits import format_money


def create_group(name: str, creator: int) -> int:
    name = name.strip()
    if not name or len(name) > 60:
        raise ValueError("Group name is required (at most 60 characters).")
    with get_db():
        group_id = models.create_group(name, secrets.token_hex(4))
        models.add_member(group_id, creator)
    return group_id


def join_group(code: str, user: int) -> int:
    group = models.group_by_code(code.strip().lower())
    if not group:
        raise ValueError("No group has that invite code.")
    if models.is_member(group["id"], user):
        raise ValueError("You are already a member of that group.")
    with get_db():
        models.add_member(group["id"], user)
    return group["id"]


def leave_blocker(group_id: int, user: int) -> str | None:
    """Explain why the user's unsettled cents stop them leaving, or return None."""
    owes = owed = count = 0
    for debtor, payer, cents in models.unsettled_debts(group_id):
        if user in (debtor, payer):
            count += 1
            owes += cents if debtor == user else 0
            owed += cents if payer == user else 0
    if not count:
        return None
    return (f"You can't leave this group yet: you have {count} unsettled share(s). You owe "
            f"{format_money(owes)} and are owed {format_money(owed)}. Settle them first.")


def leave_group(group_id: int, user: int) -> None:
    """Remove the member only if no unsettled cents involve them."""
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")  # no expense can slip in between check and delete
        blocker = leave_blocker(group_id, user)
        if blocker:
            raise ValueError(blocker)
        models.remove_member(group_id, user)
