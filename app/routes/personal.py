"""One-on-one expenses outside any group."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from werkzeug.wrappers import Response

from .. import models
from ..auth import login_required
from ..services import expenses as service

bp = Blueprint("personal", __name__, url_prefix="/personal")


@bp.route("/")
@login_required
def index() -> str:
    """List one-on-one expenses, with amounts formatted from cents."""
    expenses = [(e, models.shares_for(e["id"])) for e in models.personal_expenses(g.user["id"])]
    return render_template("personal.html", expenses=expenses)


@bp.post("/")
@login_required
def add() -> Response:
    """Add a one-on-one expense from form input."""
    form = request.form
    other = models.user_by_user_id(form.get("other", "").strip().lower())
    try:
        if not other or other["id"] == g.user["id"]:
            raise ValueError("Enter the user ID of another registered user.")
        payer = {"me": g.user["id"], "them": other["id"]}.get(form.get("paid_by"))
        if payer is None:
            raise ValueError("Choose who paid.")
        service.add_expense(g.user, None, form.get("description", ""), form.get("amount", ""),
                            payer, form.get("split_type", ""), [g.user["id"], other["id"]],
                            [form.get("value_me", ""), form.get("value_them", "")])
        flash("Expense added.", "success")
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("personal.index"))
