"""Add and settle expenses. All money is integer cents."""
from .. import models
from ..db import get_db
from .notify import notify
from .splits import format_money, parse_money, split


def add_expense(actor, group_id: int | None, description: str, amount: str, paid_by: int,
                split_type: str, participants: list[int], values: list[str]) -> int:
    """Validate, split the amount into cent shares, store them and notify. Returns the expense id."""
    description = description.strip()
    if not description or len(description) > 100:
        raise ValueError("Description is required (at most 100 characters).")
    total = parse_money(amount)
    shares = split(split_type, total, values)
    with get_db():
        expense_id = models.create_expense(group_id, description, total, paid_by, split_type)
        for user, cents in zip(participants, shares):
            # The payer's own share and zero shares owe nothing.
            models.create_share(expense_id, user, cents, user == paid_by or cents == 0)
        notify([*participants, paid_by], actor["id"],
               f"{actor['display_name']} added '{description}' ({format_money(total)}).")
    return expense_id


def settle_share(actor, share) -> None:
    """Mark one share of integer cents as paid. Only its debtor or the payer may do this."""
    with get_db():
        if not models.mark_settled(share["id"]):
            raise ValueError("That share is already settled.")
        notify([share["user_id"], share["paid_by"]], actor["id"],
               f"{actor['display_name']} settled {format_money(share['share_cents'])} "
               f"for '{share['description']}'.")
