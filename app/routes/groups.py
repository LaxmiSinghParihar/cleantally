"""Group pages."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from .. import models
from ..auth import login_required
from ..services import groups as service
from ..services.balances import compute_balances, settle_plan

bp = Blueprint("groups", __name__)


def member_group(group_id: int):
    """Return the group, or 403/404 if the current user may not see it."""
    group = models.group_by_id(group_id)
    if not group:
        abort(404)
    if not models.is_member(group_id, g.user["id"]):
        abort(403)
    return group


@bp.route("/")
@login_required
def index():
    return render_template("groups.html", groups=models.groups_for(g.user["id"]))


@bp.post("/groups")
@login_required
def create():
    try:
        group_id = service.create_group(request.form.get("name", ""), g.user["id"])
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("groups.index"))
    flash("Group created.", "success")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.post("/groups/join")
@login_required
def join():
    try:
        group_id = service.join_group(request.form.get("code", ""), g.user["id"])
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("groups.index"))
    flash("You joined the group.", "success")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.route("/groups/<int:group_id>")
@login_required
def detail(group_id: int) -> str:
    """Show a group's expenses, with amounts formatted from cents."""
    group = member_group(group_id)
    expenses = [(e, models.shares_for(e["id"])) for e in models.group_expenses(group_id)]
    return render_template("group.html", group=group, members=models.members(group_id),
                           expenses=expenses)


@bp.post("/groups/<int:group_id>/leave")
@login_required
def leave(group_id: int):
    member_group(group_id)
    try:
        service.leave_group(group_id, g.user["id"])
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("groups.detail", group_id=group_id))
    flash("You left the group.", "success")
    return redirect(url_for("groups.index"))


@bp.route("/groups/<int:group_id>/settle-up")
@login_required
def settle_up(group_id: int) -> str:
    """Show cent balances and the fewest payments that clear them."""
    group = member_group(group_id)
    balances = compute_balances(models.unsettled_debts(group_id))
    names = {m["id"]: m["display_name"] for m in models.members(group_id)}
    return render_template("settle_up.html", group=group, names=names, balances=balances,
                           plan=settle_plan(balances))
