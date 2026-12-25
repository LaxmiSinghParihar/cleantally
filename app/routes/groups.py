"""Group pages."""
from flask import (Blueprint, abort, flash, g, redirect, render_template, request, session,
                   url_for)

from .. import models
from ..auth import login_required
from ..services import groups as service
from ..services.dashboard import dashboard
from ..services.balances import compute_balances, settle_plan, trip_summary
from ..services.splits import split_equal

bp = Blueprint("groups", __name__)


def member_group(group_id: int):
    """Return the group, or 403/404 if the current user may not see it."""
    group = models.group_by_id(group_id)
    if not group:
        abort(404)
    if not models.is_member(group_id, g.user["id"]):
        abort(403)
    return group


def example_trip() -> dict:
    """The home page's worked example, in cents, calculated by the app's own logic."""
    people = ["Asha", "Bilal", "Chen", "Divya"]
    bills = [("Hotel, 2 nights", 0, 400000), ("Meals", 1, 240000), ("Cab rides", 2, 120000)]
    debts = [(person, payer, share) for _, payer, cents in bills
             for person, share in enumerate(split_equal(cents, len(people)))]
    total = sum(cents for *_, cents in bills)
    return {"people": people, "bills": bills, "total": total, "each": total // len(people),
            "plan": settle_plan(compute_balances(debts))}


@bp.route("/")
def index():
    """Landing page for visitors; the dashboard once logged in."""
    if g.user is None:
        return render_template("landing.html", trip=example_trip())
    return render_template("home.html", **dashboard(g.user["id"]))


@bp.route("/groups")
@login_required
def group_list():
    """All of the user's groups."""
    cards = service.overview(g.user["id"])
    return render_template("groups.html", groups=cards,
                           owed=sum(c["balance"] for c in cards if c["balance"] > 0),
                           owes=-sum(c["balance"] for c in cards if c["balance"] < 0))


@bp.post("/groups")
@login_required
def create():
    try:
        group_id = service.create_group(request.form.get("name", ""), g.user["id"])
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("groups.group_list"))
    flash("Group created.", "success")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.post("/groups/join")
@login_required
def join():
    code = request.form.get("code", "").strip().lower()
    group = models.group_by_code(code)
    if group and any(m["is_guest"] for m in models.members(group["id"])):
        return redirect(url_for("groups.invite", code=code))  # ask "are you one of these?"
    return join_with(code)


@bp.route("/groups/<int:group_id>")
@login_required
def detail(group_id: int) -> str:
    """Show a group's expenses, with amounts formatted from cents."""
    group = member_group(group_id)
    expenses = [(e, models.shares_for(e["id"])) for e in models.group_expenses(group_id)]
    total, summary = trip_summary(expenses)
    return render_template("group.html", group=group, members=models.members(group_id),
                           expenses=expenses, total=total, summary=summary)


@bp.route("/join/<code>", methods=["GET", "POST"])
def invite(code: str):
    """Invite link: log in first if needed, then confirm joining."""
    if g.user is None:
        session["next_join"] = code
        flash("Log in or sign up to join the group.", "success")
        return redirect(url_for("auth.login"))
    session.pop("next_join", None)
    group = models.group_by_code(code)
    if not group:
        flash("That invite link is not valid.", "error")
        return redirect(url_for("groups.group_list"))
    if models.is_member(group["id"], g.user["id"]):
        return redirect(url_for("groups.detail", group_id=group["id"]))
    if request.method == "POST":
        return join_with(code, request.form.get("claim", type=int))
    guests = [m for m in models.members(group["id"]) if m["is_guest"]]
    return render_template("join.html", group=group, guests=guests)


def join_with(code: str, claim: int | None = None):
    """Join by code and go to the group."""
    try:
        group_id = service.join_group(code, g.user["id"], claim)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("groups.group_list"))
    flash("You joined the group.", "success")
    return redirect(url_for("groups.detail", group_id=group_id))


def owned_group(group_id: int):
    """Return the group if the current user owns it, else 403/404."""
    group = member_group(group_id)
    if group["owner_id"] != g.user["id"]:
        abort(403)
    return group


@bp.post("/groups/<int:group_id>/people")
@login_required
def add_person(group_id: int):
    member_group(group_id)
    try:
        service.add_person(group_id, request.form.get("name", ""))
        flash("Person added. You can now include them in a bill.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.post("/groups/<int:group_id>/people/<int:person_id>/remove")
@login_required
def remove_person(group_id: int, person_id: int):
    owned_group(group_id)
    try:
        service.remove_person(group_id, person_id)
        flash("Person removed.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("groups.detail", group_id=group_id))


@bp.route("/help")
@login_required
def help_page():
    """The tutorial."""
    return render_template("help.html")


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
    return redirect(url_for("groups.group_list"))


@bp.route("/groups/<int:group_id>/settle-up")
@login_required
def settle_up(group_id: int) -> str:
    """Show cent balances and the fewest payments that clear them."""
    group = member_group(group_id)
    balances = compute_balances(models.unsettled_debts(group_id))
    names = {m["id"]: m["display_name"] for m in models.members(group_id)}
    return render_template("settle_up.html", group=group, names=names, balances=balances,
                           plan=settle_plan(balances))
