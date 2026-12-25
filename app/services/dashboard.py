"""Everything one user needs on their home page. All money is integer cents."""
from .. import models
from .groups import overview


def dashboard(user: int) -> dict:
    """Open amounts across groups and one-on-one, per-group spending and recent activity."""
    to_pay, to_get = [], []
    for row in models.open_shares(user):
        (to_pay if row["user_id"] == user else to_get).append(row)
    groups = overview(user)
    top = max((g["total"] for g in groups), default=0)
    spending = [{**g, "percent": g["total"] * 100 // top}
                for g in sorted(groups, key=lambda g: -g["total"])[:6] if g["total"]] if top else []
    return {"to_pay": to_pay, "to_get": to_get, "groups": groups, "spending": spending,
            "owe": sum(r["share_cents"] for r in to_pay),
            "owed": sum(r["share_cents"] for r in to_get),
            "recent": models.notifications_for(user)[:8]}
