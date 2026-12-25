"""Group expenses and settling."""
from flask import Blueprint, abort, flash, g, redirect, request, url_for
from werkzeug.wrappers import Response

from .. import models
from ..auth import login_required
from ..services import expenses as service
from .groups import member_group

bp = Blueprint("expenses", __name__)


@bp.post("/groups/<int:group_id>/expenses")
@login_required
def add(group_id: int) -> Response:
    """Add a group expense from form input."""
    member_group(group_id)
    form = request.form
    chosen = set(form.getlist("participants"))
    ids = [m["id"] for m in models.members(group_id)]
    participants = [i for i in ids if str(i) in chosen]  # join order decides leftover cents
    try:
        if len(participants) != len(chosen):
            raise ValueError("Every participant must be a group member, listed once.")
        paid_by = next((i for i in ids if str(i) == form.get("paid_by")), None)
        if paid_by is None:
            raise ValueError("Choose who paid.")
        service.add_expense(g.user, group_id, form.get("description", ""), form.get("amount", ""),
                            paid_by, form.get("split_type", ""), participants,
                            [form.get(f"value_{i}", "") for i in participants])
        flash("Expense added.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.post("/shares/<int:share_id>/settle")
@login_required
def settle(share_id: int) -> Response:
    """Settle one cent share."""
    share = models.share_detail(share_id)
    if not share:
        abort(404)
    if share["group_id"] is not None:
        member_group(share["group_id"])
        back = url_for("groups.detail", group_id=share["group_id"])
    else:
        back = url_for("personal.index")
    if g.user["id"] not in (share["user_id"], share["paid_by"]):
        abort(403)
    try:
        service.settle_share(g.user, share)
        flash("Settled.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(back)
