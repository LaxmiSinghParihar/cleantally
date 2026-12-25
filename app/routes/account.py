"""Policies (public) and the signed-in user's account."""
import json

from flask import (Blueprint, Response, flash, g, redirect, render_template, request, session,
                   url_for)
from werkzeug.security import check_password_hash

from ..auth import login_required
from ..services import account as service

bp = Blueprint("account", __name__)


@bp.route("/privacy")
def privacy():
    return render_template("privacy.html", updated=service.TERMS_VERSION)


@bp.route("/terms")
def terms():
    return render_template("terms.html", updated=service.TERMS_VERSION)


@bp.route("/cookies")
def cookies():
    return render_template("cookies.html", updated=service.TERMS_VERSION)


@bp.route("/account", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        try:
            service.update_profile(g.user["id"], request.form.get("display_name", ""),
                                   request.form.get("email", ""))
            flash("Your details were saved.", "success")
            return redirect(url_for("account.index"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("account.html")


@bp.route("/account/export")
@login_required
def export():
    return Response(json.dumps(service.export(g.user), indent=2), mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=cleantally-data.json",
                             "Cache-Control": "no-store"})


@bp.post("/account/delete")
@login_required
def delete():
    if not check_password_hash(g.user["password_hash"], request.form.get("password", "")):
        flash("That password is not correct. Your account was not deleted.", "error")
        return redirect(url_for("account.index"))
    service.delete_account(g.user["id"])
    session.clear()
    flash("Your account and personal details were deleted.", "success")
    return redirect(url_for("auth.login"))
