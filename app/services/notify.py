"""Write personalised notifications. Callers own the transaction.

The person who acted gets an already-read copy, so it shows in their history without a badge.
"""
from .. import models
from .splits import format_money


def _send(user: int, kind: str, title: str, message: str, group_id: int | None, actor: int) -> None:
    person = models.user_by_id(user)
    if not person["is_guest"]:  # names without an account have nowhere to read it
        models.create_notification(user, kind, title, message, group_id, read=user == actor)


def _where(group_id: int | None) -> str:
    return models.group_by_id(group_id)["name"] if group_id is not None else "One-on-one"


def expense_event(actor, expense_id: int, verb: str, also: tuple[int, ...] = ()) -> None:
    """Tell each person on an expense what it means for them, with amounts from integer cents."""
    expense = models.expense_by_id(expense_id)
    shares = {s["user_id"]: s for s in models.shares_for(expense_id)}
    payer, group_id = expense["paid_by"], expense["group_id"]
    title = f"{'New expense' if verb == 'added' else 'Expense updated'}: {_where(group_id)}"
    total, what = format_money(expense["amount_cents"]), expense["description"]
    for user in {*shares, payer, actor["id"], *also}:
        name = "You" if user == payer else expense["payer"]
        message = f"{name} paid {total} for {what}."
        if actor["id"] not in (user, payer):
            message = f"{actor['display_name']} {verb} it. {message}"
        kind, share = "expense", shares.get(user)
        if user == payer:
            back = sum(s["share_cents"] for s in shares.values() if s["user_id"] != payer and not s["settled"])
            if back:
                kind, message = "got", f"{message} You get back {format_money(back)}."
        elif not share:
            message += " You are not part of it."
        elif share["settled"]:
            message += f" Your share of {format_money(share['share_cents'])} is settled."
        else:
            kind = "owe"
            message += f" You owe {expense['payer']} {format_money(share['share_cents'])}."
        _send(user, kind, title, message, group_id, actor["id"])


def payment_event(actor, share, undone: bool = False) -> None:
    """Tell both sides that a share of integer cents was paid, or reopened."""
    expense = models.expense_by_id(share["expense_id"])
    debtor, payer = share["user_id"], share["paid_by"]
    debtor_name = models.user_by_id(debtor)["display_name"]
    amount, what, group_id = format_money(share["share_cents"]), share["description"], share["group_id"]
    left = sum(s["share_cents"] for s in models.shares_for(share["expense_id"])
               if s["user_id"] != payer and not s["settled"])
    for user in {debtor, payer, actor["id"]}:
        if undone:
            kind, title = "owe", f"Payment reversed: {_where(group_id)}"
            owes = "You owe" if user == debtor else f"{debtor_name} owes"
            to = "you" if user == payer else expense["payer"]
            message = f"{actor['display_name']} marked {amount} for {what} as unpaid. {owes} {to} {amount}."
        elif user == payer:
            kind, title = "got", f"You got {amount}"
            rest = f"{format_money(left)} still to come." if left else "Everyone has paid you."
            message = f"{debtor_name} paid you for {what}. {rest}"
        elif user == debtor:
            kind, title = "paid", f"You paid {amount}"
            message = f"Paid to {expense['payer']} for {what}."
            if actor["id"] != debtor:
                message = f"{actor['display_name']} marked it. {message}"
        else:
            kind, title = "paid", f"Payment recorded: {_where(group_id)}"
            message = f"{debtor_name} paid {expense['payer']} {amount} for {what}."
        _send(user, kind, title, message, group_id, actor["id"])


def group_created(group_id: int, user: int) -> None:
    _send(user, "group", f"New group: {_where(group_id)}",
          "Your group is ready. Invite friends or add their names.", group_id, user)


def member_joined(group_id: int, user: int, claimed: str | None = None) -> None:
    """Welcome the newcomer and tell the other members."""
    name, group = models.user_by_id(user)["display_name"], _where(group_id)
    for member in models.members(group_id):
        if member["id"] == user:
            _send(user, "group", f"You joined {group}", "Its expenses are now visible to you.",
                  group_id, user)
        else:
            alias = f" They were listed as {claimed}." if claimed else ""
            _send(member["id"], "group", f"New member: {group}", f"{name} joined.{alias}",
                  group_id, user)
