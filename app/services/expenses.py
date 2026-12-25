"""Add and settle expenses. All money is integer cents."""
from .. import models
from ..db import get_db
from .groups import create_person
from .notify import notify
from .splits import format_money, parse_money, split


def _validate(description: str, amount: str, split_type: str,
              values: list[str]) -> tuple[str, int, list[int]]:
    """Check the form input and return (description, total cents, cent shares)."""
    description = description.strip()
    if not description or len(description) > 100:
        raise ValueError("Description is required (at most 100 characters).")
    total = parse_money(amount)
    return description, total, split(split_type, total, values)


def _save_shares(expense_id: int, paid_by: int, split_type: str, participants: list[int],
                 shares: list[int], values: list[str]) -> None:
    """Store cent shares. The payer's own share and zero shares owe nothing."""
    for user, cents, value in zip(participants, shares, values):
        models.create_share(expense_id, user, cents, user == paid_by or cents == 0,
                            None if split_type == "equal" else value.strip())


def add_expense(actor, group_id: int | None, description: str, amount: str, paid_by: int,
                split_type: str, participants: list[int], values: list[str],
                new_people: list[tuple[str, str]] | None = None) -> int:
    """Validate, split the amount into cent shares, store them and notify. Returns the expense id.

    new_people are (name, percent or amount) pairs typed on the bill; they join the group.
    """
    new_people = new_people or []
    values = [*values, *(value for _, value in new_people)]
    description, total, shares = _validate(description, amount, split_type, values)
    with get_db():  # a rejected name rolls back the whole bill
        participants = [*participants, *(create_person(group_id, name) for name, _ in new_people)]
        expense_id = models.create_expense(group_id, description, total, paid_by, split_type,
                                           actor["id"])
        _save_shares(expense_id, paid_by, split_type, participants, shares, values)
        notify([*participants, paid_by], actor["id"],
               f"{actor['display_name']} added '{description}' ({format_money(total)}).")
    return expense_id


def is_locked(expense) -> bool:
    """True once any cents were paid back: amounts may then no longer be edited."""
    return any(s["settled"] and s["share_cents"] and s["user_id"] != expense["paid_by"]
               for s in models.shares_for(expense["id"]))


def edit_expense(actor, expense, description: str, amount: str = "", paid_by: int = 0,
                 split_type: str = "", participants: list[int] | None = None,
                 values: list[str] | None = None) -> None:
    """Edit an expense in cents. A locked expense only accepts a new description."""
    db = get_db()
    with db:
        db.execute("BEGIN IMMEDIATE")  # nothing can be settled between check and rewrite
        involved = [s["user_id"] for s in models.shares_for(expense["id"])]
        if is_locked(expense):
            description = description.strip()
            if not description or len(description) > 100:
                raise ValueError("Description is required (at most 100 characters).")
            total, paid_by, split_type = expense["amount_cents"], expense["paid_by"], expense["split_type"]
            models.update_expense(expense["id"], description, total, paid_by, split_type)
        else:
            description, total, shares = _validate(description, amount, split_type, values)
            models.update_expense(expense["id"], description, total, paid_by, split_type)
            for user in set(involved) - set(participants):
                models.delete_share(expense["id"], user)
            _save_shares(expense["id"], paid_by, split_type, participants, shares, values)
            involved += [*participants, paid_by]
        notify(involved, actor["id"],
               f"{actor['display_name']} edited '{description}' ({format_money(total)}).")


def settle_share(actor, share) -> None:
    """Mark one share of integer cents as paid. Only its debtor or the payer may do this."""
    with get_db():
        if not models.mark_settled(share["id"]):
            raise ValueError("That share is already settled.")
        notify([share["user_id"], share["paid_by"]], actor["id"],
               f"{actor['display_name']} settled {format_money(share['share_cents'])} "
               f"for '{share['description']}'.")


def reopen_share(actor, share) -> None:
    """Undo settling one share of integer cents."""
    with get_db():
        if not models.reopen_share(share["id"]):
            raise ValueError("That share is not settled.")
        notify([share["user_id"], share["paid_by"]], actor["id"],
               f"{actor['display_name']} marked {format_money(share['share_cents'])} "
               f"for '{share['description']}' as unpaid again.")
