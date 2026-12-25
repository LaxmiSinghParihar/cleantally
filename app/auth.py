"""Sign-up, login, logout and the login_required decorator."""
import functools
import re
import sqlite3

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import models
from .db import get_db
from .services.account import TERMS_VERSION

bp = Blueprint("auth", __name__)
USER_ID_RE = re.compile(r"[a-z0-9_]{3,20}")
LOGIN_ERROR = "Invalid user ID or password"
# Checked when the user does not exist, so both failures take similar time.
_DUMMY_HASH = generate_password_hash("not-a-real-password")


def login_required(view):
    """Redirect anonymous visitors to the login page."""
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


@bp.before_app_request
def load_user() -> None:
    pk = session.get("user")
    user = models.user_by_id(pk) if pk else None
    g.user = None if user is None or user["is_guest"] else user  # deleted accounts are signed out


def _signup_error(user_id: str, name: str, email: str, password: str, confirm: str) -> str | None:
    if not all((user_id, name, email, password, confirm)):
        return "All fields are required."
    if not USER_ID_RE.fullmatch(user_id):
        return "User ID must be 3-20 characters: letters, digits and underscores only."
    if len(name) > 50:
        return "Display name must be at most 50 characters."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    if password != confirm:
        return "Passwords do not match."
    if models.user_by_user_id(user_id):
        return "That user ID is already taken."
    if models.user_by_email(email):
        return "That email is already registered."
    return None


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        f = request.form
        user_id = f.get("user_id", "").strip()
        # Check ASCII first: lower() maps some non-ASCII characters into a-z.
        user_id = user_id.lower() if user_id.isascii() else user_id
        name, email = f.get("display_name", "").strip(), f.get("email", "").strip().lower()
        password = f.get("password", "")
        error = _signup_error(user_id, name, email, password, f.get("confirm_password", ""))
        if not error and f.get("agree") != "yes":
            error = "Please accept the Terms of Service and Privacy Policy to continue."
        if not error:
            try:
                with get_db():
                    pk = models.create_user(user_id, name, email, generate_password_hash(password))
                    models.record_consent(pk, TERMS_VERSION)
            except sqlite3.IntegrityError:
                error = "That user ID or email is already registered."
        if not error:
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
        flash(error, "error")
    return render_template("signup.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = models.login_user(request.form.get("user_id", "").strip().lower())
        ok = check_password_hash(user["password_hash"] if user else _DUMMY_HASH,
                                 request.form.get("password", ""))
        if user and ok:
            code = session.get("next_join")
            session.clear()
            session["user"] = user["id"]
            if code:
                return redirect(url_for("groups.invite", code=code))
            return redirect(url_for("groups.index"))
        flash(LOGIN_ERROR, "error")
    return render_template("login.html")


@bp.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("auth.login"))
