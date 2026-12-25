"""The current user's notifications."""
from flask import Blueprint, abort, flash, g, redirect, render_template, url_for

from .. import models
from ..auth import login_required
from ..db import get_db

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@bp.app_context_processor
def unread() -> dict:
    return {"unread": models.unread_count(g.user["id"]) if g.get("user") else 0}


@bp.route("/")
@login_required
def index():
    return render_template("notifications.html", items=models.notifications_for(g.user["id"]))


@bp.post("/<int:notification_id>/read")
@login_required
def read(notification_id: int):
    with get_db():
        if not models.mark_read(g.user["id"], notification_id):
            abort(404)
    return redirect(url_for("notifications.index"))


@bp.post("/read-all")
@login_required
def read_all():
    with get_db():
        models.mark_read(g.user["id"])
    flash("All notifications marked as read.", "success")
    return redirect(url_for("notifications.index"))
