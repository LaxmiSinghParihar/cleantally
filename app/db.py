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


# Columns added after 1.0.0, so existing databases keep their data.
NEW_COLUMNS = [
    ("users", "is_guest", "INTEGER NOT NULL DEFAULT 0"),
    ("groups", "owner_id", "INTEGER REFERENCES users(id)"),
    ("expenses", "created_by", "INTEGER REFERENCES users(id)"),
    ("expenses", "share_token", "TEXT"),
    ("expense_shares", "input_value", "TEXT"),
    ("notifications", "kind", "TEXT"),
    ("users", "terms_accepted_at", "TEXT"),
    ("users", "terms_version", "TEXT"),
    ("notifications", "title", "TEXT"),
    ("notifications", "group_id", "INTEGER REFERENCES groups(id)"),
]


def migrate(db: sqlite3.Connection) -> None:
    """Add missing columns and give older groups an owner (their earliest member)."""
    for table, column, definition in NEW_COLUMNS:
        if column not in {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}:
            db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS expense_token ON expenses (share_token)")
    db.execute("UPDATE groups SET owner_id = (SELECT m.user_id FROM group_members m "
               "JOIN users u ON u.id = m.user_id WHERE m.group_id = groups.id AND u.is_guest = 0 "
               "ORDER BY m.rowid LIMIT 1) WHERE owner_id IS NULL")
    db.commit()


def init_app(app: Flask) -> None:
    """Create missing tables and register teardown."""
    app.teardown_appcontext(close_db)
    with app.app_context():
        get_db().executescript(SCHEMA.read_text())
        migrate(get_db())
