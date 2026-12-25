"""CleanTally application factory."""
import os
import secrets

from flask import Flask, abort, request, session
from werkzeug.middleware.proxy_fix import ProxyFix

from . import auth, db
from .icons import avatar, icon
from .routes import account, expenses, groups, notifications, personal
from .services.splits import format_money


def _csrf_token() -> str:
    return session.setdefault("csrf", secrets.token_hex(16))


def create_app(test_config: dict | None = None) -> Flask:
    """Build the app. SECRET_KEY and DATABASE_PATH come from the environment."""
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DATABASE_PATH=os.environ.get("DATABASE_PATH", "cleantally.db"),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE") == "1",
        CSRF_ENABLED=True,
        CONTACT_NAME=os.environ.get("CONTACT_NAME") or "CleanTally team",
        CONTACT_EMAIL=os.environ.get("CONTACT_EMAIL") or "privacy@example.com",
    )
    app.config.update(test_config or {})
    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set it.")

    @app.before_request
    def check_csrf() -> None:
        if app.config["CSRF_ENABLED"] and request.method == "POST":
            sent = request.form.get("csrf_token", "")
            if not secrets.compare_digest(sent.encode(), session.get("csrf", "").encode() or b"-"):
                abort(400, "Your form expired. Reload the page and try again.")

    app.jinja_env.filters["money"] = format_money
    app.jinja_env.globals.update(icon=icon, avatar=avatar)
    app.jinja_env.globals["csrf_token"] = _csrf_token
    if app.config["SESSION_COOKIE_SECURE"]:  # behind an HTTPS proxy: build https:// links
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)
    db.init_app(app)
    app.register_blueprint(auth.bp)
    for module in (groups, expenses, personal, notifications, account):
        app.register_blueprint(module.bp)
    return app
