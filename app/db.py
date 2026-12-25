"""SQLite connection handling."""
import sqlite3
from pathlib import Path

from flask import Flask, current_app, g

SCHEMA = Path(__file__).resolve().parent.parent / "schema.sql"


def get_db() -> sqlite3.Connection:
    """Return the connection for the current request, opening it if needed."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    """Close the request's connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app: Flask) -> None:
    """Create missing tables and register teardown."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        get_db().executescript(SCHEMA.read_text())
