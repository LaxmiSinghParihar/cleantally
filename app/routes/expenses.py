"""Group expenses, editing, settling and bill links."""
import secrets

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from .. import models
from ..auth import login_required
from ..db import get_db
from ..services import expenses as service
from .groups import member_group

bp = Blueprint("expenses", __name__)


def read_split(people: list, form) -> tuple[int, list[int], list[str]]:
    # new_name / new_value pairs are read separately by new_people().
    """Read payer, participants and their typed percent or amount values from the form."""
    chosen = set(form.getlist("participants"))
    ids = [p["id"] for p in people]
    participants = [i for i in ids if str(i) in chosen]  # join order decides leftover cents
    if len(participants) != len(chosen):
        raise ValueError("Every participant must be a group member, listed once.")
    paid_by = next((i for i in ids if str(i) == form.get("paid_by")), None)
    if paid_by is None:
        raise ValueError("Choose who paid.")
    return paid_by, participants, [form.get(f"value_{i}", "") for i in participants]


def new_people(form) -> list[tuple[str, str]]:
    """Names typed on the bill with their percent or amount; blank rows are ignored."""
    pairs = zip(form.getlist("new_name"), form.getlist("new_value"))
    return [(name, value) for name, value in pairs if name.strip() or value.strip()]


def back_url(expense) -> str:
    """The page an expense's money lines are listed on."""
    if expense["group_id"] is None:
        return url_for("personal.index")
    return url_for("groups.detail", group_id=expense["group_id"])


def can_edit(expense, group=None) -> bool:
    """Who may change an expense's cents: payer, creator, or the group's owner."""
    owner = group["owner_id"] if group else None
    return g.user["id"] in (expense["paid_by"], expense["created_by"], owner)


def editable_expense(expense_id: int):
    """Return the expense and its group, or 403/404."""
    expense = models.expense_by_id(expense_id)
    if not expense:
        abort(404)
    group = member_group(expense["group_id"]) if expense["group_id"] is not None else None
    if not can_edit(expense, group):
        abort(403)
    return expense, group


@bp.post("/groups/<int:group_id>/expenses")
@login_required
def add(group_id: int) -> Response:
    """Add a group expense from form input."""
    member_group(group_id)
    form = request.form
    try:
        paid_by, participants, values = read_split(models.members(group_id), form)
        service.add_expense(g.user, group_id, form.get("description", ""), form.get("amount", ""),
                            paid_by, form.get("split_type", ""), participants, values, new_people(form))
        flash("Expense added.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.route("/expenses/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit(expense_id: int) -> str | Response:
    """Edit an expense; amounts are locked once money has been paid back."""
    expense, group = editable_expense(expense_id)
    shares = models.shares_for(expense_id)
    if group:
        people = models.members(group["id"])
    else:
        people = [models.user_by_id(s["user_id"]) for s in shares]
    locked = service.is_locked(expense)
    if request.method == "POST":
        form = request.form
        try:
            if locked:
                service.edit_expense(g.user, expense, form.get("description", ""))
            else:
                paid_by, participants, values = read_split(people, form)
                if not group and len(participants) != 2:
                    raise ValueError("A one-on-one expense needs both people.")
                service.edit_expense(g.user, expense, form.get("description", ""),
                                     form.get("amount", ""), paid_by,
                                     form.get("split_type", ""), participants, values)
            flash("Expense updated.", "success")
            return redirect(back_url(expense))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("edit_expense.html", expense=expense, people=people, locked=locked,
                           shares={s["user_id"]: s for s in shares}, back=back_url(expense))


@bp.post("/expenses/<int:expense_id>/share")
@login_required
def share(expense_id: int) -> Response:
    """Turn the public bill link on, or off with stop=1."""
    expense, _ = editable_expense(expense_id)
    with get_db():
        if request.values.get("stop"):
            models.set_share_token(expense_id, None)
            flash("Bill link turned off.", "success")
        else:
            models.set_share_token(expense_id, expense["share_token"] or secrets.token_urlsafe(16))
            flash("Bill link created. Copy it below and send it.", "success")
    return redirect(back_url(expense))


@bp.route("/bill/<token>")
def public_bill(token: str) -> Response:
    """Read-only bill for anyone holding the link; shows names and amounts only."""
    expense = models.expense_by_token(token)
    if not expense:
        abort(404)
    page = render_template("public_bill.html", expense=expense,
                           shares=models.shares_for(expense["id"]))
    return Response(page, mimetype="text/html", headers={"Referrer-Policy": "no-referrer", "X-Robots-Tag": "noindex",
                                   "Cache-Control": "no-store"})


def _share_action(share_id: int, undo: bool) -> Response:
    """Settle or reopen one cent share after checking who is asking."""
    share = models.share_detail(share_id)
    if not share:
        abort(404)
    group = member_group(share["group_id"]) if share["group_id"] is not None else None
    user = g.user["id"]
    # The group owner or whoever added the bill acts for people without an account.
    helper = (share["debtor_guest"] or share["payer_guest"]) and user in (
        share["created_by"], group["owner_id"] if group else None)
    allowed = user in (share["user_id"], share["paid_by"]) or helper
    if undo and group:
        allowed = allowed or user == group["owner_id"]
    if not allowed:
        abort(403)
    try:
        if not undo:
            service.settle_share(g.user, share)
            flash("Settled. Marked as paid.", "success")
        else:
            if group and not (models.is_member(group["id"], share["user_id"])
                              and models.is_member(group["id"], share["paid_by"])):
                raise ValueError("That person has left the group.")
            if share["user_id"] == share["paid_by"] or not share["share_cents"]:
                raise ValueError("There is nothing to undo for that share.")
            service.reopen_share(g.user, share)
            flash("Marked as unpaid again.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(back_url(share))


@bp.post("/shares/<int:share_id>/settle")
@login_required
def settle(share_id: int) -> Response:
    """Settle one cent share."""
    return _share_action(share_id, undo=False)


@bp.post("/shares/<int:share_id>/undo")
@login_required
def undo(share_id: int) -> Response:
    """Undo settling one cent share."""
    return _share_action(share_id, undo=True)
