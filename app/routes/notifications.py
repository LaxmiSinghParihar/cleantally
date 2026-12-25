"""The current user's notifications."""
from datetime import datetime, timezone

from flask import (Blueprint, abort, flash, g, jsonify, redirect, render_template, request,
                   url_for)

from .. import models
from ..auth import login_required
from ..db import get_db
from ..services.dashboard import dashboard

bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@bp.app_context_processor
def unread() -> dict:
    return {"unread": models.unread_count(g.user["id"]) if g.get("user") else 0}


ICONS = {"expense": "receipt-text", "owe": "circle-alert", "got": "circle-check",
         "paid": "check", "group": "users"}


def ago(created: str, now: datetime) -> str:
    """A short, friendly age for a UTC timestamp."""
    seconds = (now - datetime.fromisoformat(created).replace(tzinfo=timezone.utc)).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400:
        return f"{int(seconds // 3600)} h ago"
    return datetime.fromisoformat(created).strftime("%d %b")


@bp.route("/")
@login_required
def index():
    now = datetime.now(timezone.utc)
    sections: dict[str, list] = {}
    for row in models.notifications_for(g.user["id"]):
        item = dict(row, ago=ago(row["created_at"], now), icon=ICONS.get(row["kind"], "bell"),
                    link=None)
        if row["group_id"] and models.is_member(row["group_id"], g.user["id"]):
            item["link"] = url_for("groups.detail", group_id=row["group_id"])
        elif row["kind"] and not row["group_id"]:
            item["link"] = url_for("personal.index")
        day = "Today" if row["created_at"][:10] == now.date().isoformat() else "Earlier"
        sections.setdefault(day, []).append(item)
    return render_template("notifications.html", sections=sections,
                           money_now=dashboard(g.user["id"]))


@bp.route("/latest")
@login_required
def latest():
    """New unread items for the pop-up alerts. after=-1 only asks where to start."""
    user, after = g.user["id"], request.args.get("after", -1, type=int)
    items = [dict(r) for r in models.unread_after(user, after)] if after >= 0 else []
    last = items[-1]["id"] if items else (after if after >= 0 else models.last_notification_id(user))
    return jsonify(items=items, last=last, unread=models.unread_count(user))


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
