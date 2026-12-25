# Database

SQLite through the `sqlite3` module. The schema is in [`schema.sql`](../schema.sql) and missing tables are created at startup. Columns added after 1.0.0 (`is_guest`, `owner_id`, `created_by`, `share_token`, `input_value`) are added by `migrate()` in `app/db.py`. Foreign keys are enabled on every connection.

| Table | Purpose | Notes |
|---|---|---|
| `users` | Accounts | `user_id` and `email` unique, stored lowercase |
| `groups` | Groups | `invite_code` is how others join |
| `group_members` | Membership | composite key prevents duplicates |
| `expenses` | Expenses | `group_id` NULL means one-on-one |
| `expense_shares` | Who owes what | the payer's own share and zero shares start settled |
| `notifications` | Messages | private to `user_id` |

All amounts are integer cents. Balances are computed from unsettled shares, never stored.

Back up by copying the database file while the app is stopped.
