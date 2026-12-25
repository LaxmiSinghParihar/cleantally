"""All SQL lives here. Writers do not commit; callers use `with get_db():` for transactions."""
import sqlite3

from .db import get_db


def _one(sql: str, *args) -> sqlite3.Row | None:
    return get_db().execute(sql, args).fetchone()


def _all(sql: str, *args) -> list[sqlite3.Row]:
    return get_db().execute(sql, args).fetchall()


def _run(sql: str, *args) -> sqlite3.Cursor:
    return get_db().execute(sql, args)


# Users
def create_user(user_id: str, display_name: str, email: str, password_hash: str) -> int:
    return _run("INSERT INTO users (user_id, display_name, email, password_hash) VALUES (?,?,?,?)",
                user_id, display_name, email, password_hash).lastrowid


def user_by_id(pk: int):
    return _one("SELECT * FROM users WHERE id = ?", pk)


def user_by_user_id(user_id: str):
    return _one("SELECT * FROM users WHERE user_id = ?", user_id)


def user_by_email(email: str):
    return _one("SELECT * FROM users WHERE email = ?", email)


def create_guest(display_name: str, handle: str) -> int:
    # "!" is not a valid hash, and login also excludes guests.
    return _run("INSERT INTO users (user_id, display_name, email, password_hash, is_guest) "
                "VALUES (?,?,?,'!',1)", handle, display_name, f"{handle}@guest.invalid").lastrowid


def login_user(identifier: str):
    """A registered account matching a user ID or email."""
    column = "email" if "@" in identifier else "user_id"
    return _one(f"SELECT * FROM users WHERE {column} = ? AND is_guest = 0", identifier)


def record_consent(user: int, version: str) -> None:
    _run("UPDATE users SET terms_accepted_at = CURRENT_TIMESTAMP, terms_version = ? WHERE id = ?",
         version, user)


def update_user(user: int, display_name: str, email: str) -> None:
    _run("UPDATE users SET display_name = ?, email = ? WHERE id = ?", display_name, email, user)


def erase_user(user: int, handle: str) -> None:
    """Remove identity and notifications; the row remains so shared records stay whole."""
    _run("UPDATE users SET user_id = ?, display_name = 'Deleted user', email = ?, password_hash = '!', "
         "is_guest = 1, terms_accepted_at = NULL, terms_version = NULL WHERE id = ?",
         handle, f"{handle}@deleted.invalid", user)
    _run("DELETE FROM notifications WHERE user_id = ?", user)


def expenses_involving(user: int) -> list[sqlite3.Row]:
    """Expenses the user paid or shares; amounts are integer cents."""
    return _all("SELECT e.description, e.amount_cents, e.created_at, p.display_name AS payer, "
                "g.name AS group_name, s.share_cents, s.settled FROM expenses e "
                "JOIN users p ON p.id = e.paid_by LEFT JOIN groups g ON g.id = e.group_id "
                "LEFT JOIN expense_shares s ON s.expense_id = e.id AND s.user_id = ? "
                "WHERE e.paid_by = ? OR s.user_id IS NOT NULL ORDER BY e.id", user, user)


# Groups
def create_group(name: str, invite_code: str, owner: int) -> int:
    return _run("INSERT INTO groups (name, invite_code, owner_id) VALUES (?,?,?)",
                name, invite_code, owner).lastrowid


def set_owner(group_id: int, user: int | None) -> None:
    _run("UPDATE groups SET owner_id = ? WHERE id = ?", user, group_id)


def group_by_id(group_id: int):
    return _one("SELECT * FROM groups WHERE id = ?", group_id)


def group_by_code(code: str):
    return _one("SELECT * FROM groups WHERE invite_code = ?", code)


def groups_for(user: int):
    return _all("SELECT g.* FROM groups g JOIN group_members m ON m.group_id = g.id "
                "WHERE m.user_id = ? ORDER BY g.name", user)


def add_member(group_id: int, user: int) -> None:
    _run("INSERT INTO group_members (group_id, user_id) VALUES (?,?)", group_id, user)


def remove_member(group_id: int, user: int) -> None:
    _run("DELETE FROM group_members WHERE group_id = ? AND user_id = ?", group_id, user)


def is_member(group_id: int, user: int) -> bool:
    return _one("SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?", group_id, user) is not None


def members(group_id: int):
    """Members in join order."""
    return _all("SELECT u.* FROM users u JOIN group_members m ON m.user_id = u.id "
                "WHERE m.group_id = ? ORDER BY m.rowid", group_id)


def reassign_person(group_id: int, old: int, new: int) -> None:
    """Move one person's cent shares and payments in a group to another user."""
    _run("UPDATE expense_shares SET user_id = ? WHERE user_id = ? AND expense_id IN "
         "(SELECT id FROM expenses WHERE group_id = ?)", new, old, group_id)
    _run("UPDATE expenses SET paid_by = ? WHERE paid_by = ? AND group_id = ?", new, old, group_id)


# Expenses
def create_expense(group_id: int | None, description: str, amount_cents: int,
                   paid_by: int, split_type: str, created_by: int) -> int:
    """Insert an expense; amount_cents is integer cents."""
    return _run("INSERT INTO expenses (group_id, description, amount_cents, paid_by, split_type, "
                "created_by) VALUES (?,?,?,?,?,?)", group_id, description, amount_cents, paid_by,
                split_type, created_by).lastrowid


def expense_by_id(expense_id: int) -> sqlite3.Row | None:
    """One expense; its amount is integer cents."""
    return _one(_EXPENSES + "WHERE e.id = ?", expense_id)


def expense_by_token(token: str) -> sqlite3.Row | None:
    """The expense behind a public bill link; its amount is integer cents."""
    return _one(_EXPENSES + "WHERE e.share_token = ?", token)


def set_share_token(expense_id: int, token: str | None) -> None:
    _run("UPDATE expenses SET share_token = ? WHERE id = ?", token, expense_id)


def update_expense(expense_id: int, description: str, amount_cents: int,
                   paid_by: int, split_type: str) -> None:
    """Change an expense; amount_cents is integer cents."""
    _run("UPDATE expenses SET description = ?, amount_cents = ?, paid_by = ?, split_type = ? "
         "WHERE id = ?", description, amount_cents, paid_by, split_type, expense_id)


def delete_share(expense_id: int, user: int) -> None:
    """Remove the cent share of someone no longer on the bill."""
    _run("DELETE FROM expense_shares WHERE expense_id = ? AND user_id = ?", expense_id, user)


def create_share(expense_id: int, user: int, share_cents: int, settled: bool,
                 input_value: str | None = None) -> None:
    """Insert one participant's share in integer cents."""
    _run("INSERT INTO expense_shares (expense_id, user_id, share_cents, settled, input_value) "
         "VALUES (?,?,?,?,?) ON CONFLICT (expense_id, user_id) DO UPDATE SET share_cents = "
         "excluded.share_cents, settled = excluded.settled, input_value = excluded.input_value",
         expense_id, user, share_cents, int(settled), input_value)


_EXPENSES = ("SELECT e.*, u.display_name AS payer FROM expenses e JOIN users u ON u.id = e.paid_by ")


def group_expenses(group_id: int) -> list[sqlite3.Row]:
    """A group's expenses; amounts are integer cents."""
    return _all(_EXPENSES + "WHERE e.group_id = ? ORDER BY e.id DESC", group_id)


def personal_expenses(user: int) -> list[sqlite3.Row]:
    """The user's one-on-one expenses; amounts are integer cents."""
    return _all(_EXPENSES + "WHERE e.group_id IS NULL AND (e.paid_by = ? OR EXISTS (SELECT 1 FROM "
                "expense_shares s WHERE s.expense_id = e.id AND s.user_id = ?)) ORDER BY e.id DESC",
                user, user)


def shares_for(expense_id: int) -> list[sqlite3.Row]:
    """An expense's shares in integer cents."""
    return _all("SELECT s.*, u.display_name, u.is_guest FROM expense_shares s JOIN users u ON u.id = s.user_id "
                "WHERE s.expense_id = ? ORDER BY s.id", expense_id)


def share_detail(share_id: int) -> sqlite3.Row | None:
    """One share (integer cents) with its expense details."""
    return _one("SELECT s.*, e.group_id, e.paid_by, e.created_by, e.description, d.is_guest AS debtor_guest, "
                "p.is_guest AS payer_guest FROM expense_shares s JOIN expenses e ON e.id = s.expense_id "
                "JOIN users d ON d.id = s.user_id JOIN users p ON p.id = e.paid_by WHERE s.id = ?",
                share_id)


def mark_settled(share_id: int) -> bool:
    """Mark an unpaid cent share as settled; False if already settled."""
    return _run("UPDATE expense_shares SET settled = 1 WHERE id = ? AND settled = 0", share_id).rowcount == 1


def open_shares(user: int) -> list[sqlite3.Row]:
    """Unpaid cent shares where the user owes or is owed, in groups and one-on-one."""
    return _all("SELECT s.id, s.user_id, s.share_cents, e.paid_by, e.description, e.group_id, "
                "d.display_name AS debtor, p.display_name AS payer, g.name AS group_name "
                "FROM expense_shares s JOIN expenses e ON e.id = s.expense_id "
                "JOIN users d ON d.id = s.user_id JOIN users p ON p.id = e.paid_by "
                "LEFT JOIN groups g ON g.id = e.group_id "
                "WHERE s.settled = 0 AND s.user_id != e.paid_by AND (s.user_id = ? OR e.paid_by = ?) "
                "ORDER BY e.id DESC", user, user)


def reopen_share(share_id: int) -> bool:
    """Mark a settled cent share as unpaid again."""
    return _run("UPDATE expense_shares SET settled = 0 WHERE id = ? AND settled = 1", share_id).rowcount == 1


def unsettled_debts(group_id: int | None) -> list[sqlite3.Row]:
    """(debtor, payer, cents) rows for a group."""
    return _all("SELECT s.user_id, e.paid_by, s.share_cents FROM expense_shares s JOIN expenses e "
                "ON e.id = s.expense_id WHERE e.group_id IS ? AND s.settled = 0 "
                "AND s.user_id != e.paid_by", group_id)


# Notifications
def create_notification(user: int, kind: str, title: str, message: str,
                        group_id: int | None, read: bool) -> None:
    _run("INSERT INTO notifications (user_id, kind, title, message, group_id, is_read) "
         "VALUES (?,?,?,?,?,?)", user, kind, title, message, group_id, int(read))


def unread_after(user: int, last_id: int):
    return _all("SELECT id, title, message FROM notifications WHERE user_id = ? AND is_read = 0 "
                "AND id > ? ORDER BY id LIMIT 5", user, last_id)


def last_notification_id(user: int) -> int:
    return _one("SELECT COALESCE(MAX(id), 0) FROM notifications WHERE user_id = ?", user)[0]


def notifications_for(user: int):
    return _all("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC", user)


def unread_count(user: int) -> int:
    return _one("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", user)[0]


def mark_read(user: int, notification_id: int | None = None) -> int:
    """Mark one (or all) of this user's notifications read. Returns rows matched."""
    sql, args = "UPDATE notifications SET is_read = 1 WHERE user_id = ?", [user]
    if notification_id is not None:
        sql, args = sql + " AND id = ?", args + [notification_id]
    return _run(sql, *args).rowcount
