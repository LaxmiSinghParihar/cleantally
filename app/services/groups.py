"""Group membership rules."""
import secrets

from .. import models
from ..db import get_db
from .notify import group_created, member_joined
from .splits import format_money


def create_group(name: str, creator: int) -> int:
    name = name.strip()
    if not name or len(name) > 60:
        raise ValueError("Group name is required (at most 60 characters).")
    with get_db():
        group_id = models.create_group(name, secrets.token_hex(4), creator)
        models.add_member(group_id, creator)
        group_created(group_id, creator)
    return group_id


def join_group(code: str, user: int, claim: int | None = None) -> int:
    """Join a group. Bills stay as they are unless the user claims a typed name as their own.

    Claiming moves that name's cent shares and payments to the account, amounts unchanged.
    """
    group = models.group_by_code(code.strip().lower())
    if not group:
        raise ValueError("No group has that invite code.")
    if models.is_member(group["id"], user):
        raise ValueError("You are already a member of that group.")
    with get_db():
        if claim is not None:
            person = next((m for m in models.members(group["id"])
                           if m["id"] == claim and m["is_guest"]), None)
            if not person:
                raise ValueError("That name can't be claimed.")
            models.reassign_person(group["id"], claim, user)
            models.remove_member(group["id"], claim)
        models.add_member(group["id"], user)
        if group["owner_id"] is None:
            models.set_owner(group["id"], user)
        member_joined(group["id"], user, person["display_name"] if claim is not None else None)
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
        if models.group_by_id(group_id)["owner_id"] == user:
            heir = next((m["id"] for m in models.members(group_id) if not m["is_guest"]), None)
            models.set_owner(group_id, heir)


def create_person(group_id: int, name: str) -> int:
    """Add a name without an account to the group. The caller owns the transaction."""
    name = name.strip()
    if not name or len(name) > 50:
        raise ValueError("Name is required (at most 50 characters).")
    if any(m["display_name"].casefold() == name.casefold() for m in models.members(group_id)):
        raise ValueError(f"'{name}' is already in this group. Tick them in the list instead.")
    person = models.create_guest(name, f"guest_{secrets.token_hex(6)}")
    models.add_member(group_id, person)
    return person


def add_person(group_id: int, name: str) -> None:
    """Add someone without an account to the group, by name."""
    with get_db():
        create_person(group_id, name)


def remove_person(group_id: int, person: int) -> None:
    """Remove an added name, unless unsettled cents involve them."""
    if not any(m["id"] == person and m["is_guest"] for m in models.members(group_id)):
        raise ValueError("Only names you added can be removed.")
    if leave_blocker(group_id, person):
        raise ValueError("That person still has unsettled shares. Settle them first.")
    with get_db():
        models.remove_member(group_id, person)


def overview(user: int) -> list[dict]:
    """Each of the user's groups with members, total cents spent, and cents they owe and are owed.

    The two are not netted against each other, so they match the lines on each expense.
    """
    cards = []
    for group in models.groups_for(user):
        debts = models.unsettled_debts(group["id"])
        cards.append({
            "id": group["id"], "name": group["name"],
            "members": [m["display_name"] for m in models.members(group["id"])],
            "total": sum(e["amount_cents"] for e in models.group_expenses(group["id"])),
            "owe": sum(cents for debtor, _, cents in debts if debtor == user),
            "owed": sum(cents for _, payer, cents in debts if payer == user),
        })
    return cards
