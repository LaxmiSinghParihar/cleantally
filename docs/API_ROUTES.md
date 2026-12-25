# Routes

HTML pages and form posts; there is no JSON API. Every POST needs `csrf_token`. All routes except `/`, `/signup`, `/login`, `/join/<code>` and `/bill/<token>` require login.

| Method | Path | Description |
|---|---|---|
| GET, POST | `/signup` | `user_id`, `display_name`, `email`, `password`, `confirm_password` |
| GET, POST | `/login` | `user_id` (ID or email), `password` |
| GET | `/logout` | Log out |
| GET | `/` | Public home page when logged out, your dashboard when logged in |
| GET | `/groups` | Your groups |
| POST | `/groups` | Create (`name`) |
| POST | `/groups/join` | Join (`code`) |
| GET | `/groups/<id>` | Group page (members only) |
| POST | `/groups/<id>/leave` | Leave |
| GET | `/groups/<id>/settle-up` | Balances and payment plan |
| POST | `/groups/<id>/expenses` | `description`, `amount`, `paid_by`, `split_type`, `participants`, `value_<id>`, `new_name`, `new_value` |
| POST | `/shares/<id>/settle` | Settle a share (debtor or payer; owner for added names) |
| POST | `/shares/<id>/undo` | Reopen a settled share (payer or owner) |
| GET, POST | `/expenses/<id>/edit` | Edit (payer, creator or owner) |
| POST | `/expenses/<id>/share` | Turn the bill link on; `stop=1` turns it off |
| GET | `/bill/<token>` | Public read-only bill |
| GET, POST | `/join/<code>` | Invite link |
| POST | `/groups/<id>/people` | A member adds a person (`name`) |
| POST | `/groups/<id>/people/<person_id>/remove` | Owner removes an added name |
| GET | `/help` | Tutorial |
| GET | `/privacy`, `/terms`, `/cookies` | Public policy pages |
| GET, POST | `/account` | View and edit your details |
| GET | `/account/export` | Download your data (JSON) |
| POST | `/account/delete` | Delete your account (`password`) |
| GET, POST | `/personal/` | `other`, `description`, `amount`, `paid_by` (`me`/`them`), `split_type`, `value_me`, `value_them` |
| GET | `/notifications/` | List |
| GET | `/notifications/latest?after=<id>` | New unread items as JSON, for pop-up alerts |
| POST | `/notifications/<id>/read` | Mark one read |
| POST | `/notifications/read-all` | Mark all read |

Status codes: 400 expired or missing CSRF token, 403 not a member or not involved, 404 unknown item. Validation errors redirect (or re-render) with a message.
