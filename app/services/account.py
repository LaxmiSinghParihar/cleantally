"""A user's own data: view, export, change and delete. Money is integer cents."""
import secrets

from .. import models
from ..db import get_db
from .splits import format_money

TERMS_VERSION = "2026-12-25"


def export(user) -> dict:
    """Everything stored about this user, with cent amounts shown as decimals."""
    expenses = [{"description": r["description"], "total": format_money(r["amount_cents"]),
                 "paid_by": r["payer"], "your_share": format_money(r["share_cents"] or 0),
                 "settled": bool(r["settled"]), "group": r["group_name"], "date": r["created_at"]}
                for r in models.expenses_involving(user["id"])]
    return {
        "profile": {k: user[k] for k in ("user_id", "display_name", "email",
                                         "terms_accepted_at", "terms_version")},
        "groups": [g["name"] for g in models.groups_for(user["id"])],
        "expenses": expenses,
        "notifications": [{"title": n["title"], "message": n["message"], "date": n["created_at"]}
                          for n in models.notifications_for(user["id"])],
    }


def update_profile(user: int, name: str, email: str) -> None:
    name, email = name.strip(), email.strip().lower()
    if not name or len(name) > 50:
        raise ValueError("Display name is required (at most 50 characters).")
    if "@" not in email or " " in email or "." not in email.split("@")[-1]:
        raise ValueError("Enter a valid email address.")
    other = models.user_by_email(email)
    if other and other["id"] != user:
        raise ValueError("That email is already registered.")
    with get_db():
        models.update_user(user, name, email)


def delete_account(user: int) -> None:
    """Erase personal details. Shared cent records stay, under 'Deleted user'.

    Other people's balances depend on those records, so they are kept without identity.
    """
    with get_db():
        for group in models.groups_for(user):
            models.remove_member(group["id"], user)
            if group["owner_id"] == user:
                heir = next((m["id"] for m in models.members(group["id"]) if not m["is_guest"]), None)
                models.set_owner(group["id"], heir)
        models.erase_user(user, f"deleted_{secrets.token_hex(6)}")
