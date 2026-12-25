# Routes

HTML pages and form posts; there is no JSON API. Every POST needs `csrf_token`. All routes except `/signup` and `/login` require login.

| Method | Path | Description |
|---|---|---|
| GET, POST | `/signup` | `user_id`, `display_name`, `email`, `password`, `confirm_password` |
| GET, POST | `/login` | `user_id`, `password` |
| GET | `/logout` | Log out |
| GET | `/` | Your groups |
| POST | `/groups` | Create (`name`) |
| POST | `/groups/join` | Join (`code`) |
| GET | `/groups/<id>` | Group page (members only) |
| POST | `/groups/<id>/leave` | Leave |
| GET | `/groups/<id>/settle-up` | Balances and payment plan |
| POST | `/groups/<id>/expenses` | `description`, `amount`, `paid_by`, `split_type`, `participants`, `value_<id>` |
| POST | `/shares/<id>/settle` | Settle a share (debtor or payer) |
| GET, POST | `/personal/` | `other`, `description`, `amount`, `paid_by` (`me`/`them`), `split_type`, `value_me`, `value_them` |
| GET | `/notifications/` | List |
| POST | `/notifications/<id>/read` | Mark one read |
| POST | `/notifications/read-all` | Mark all read |

Status codes: 400 expired or missing CSRF token, 403 not a member or not involved, 404 unknown item. Validation errors redirect (or re-render) with a message.
