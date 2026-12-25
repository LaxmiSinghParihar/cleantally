# Testing

```bash
pytest
```

| File | Covers |
|---|---|
| `tests/test_splits.py` | rounding, percentage and exact totals, invalid input |
| `tests/test_balances.py` | netting and minimum payment plan |
| `tests/test_leave_group.py` | leave blocking rule |
| `tests/test_auth.py` | sign-up and login rules, login_required, CSRF |
| `tests/test_features.py` | editing, email login, added names, links, database upgrade |
| `tests/test_ui.py` | no emoji in the interface |
| `tests/test_routes.py` | main flows, validation errors, access control |

Each test uses its own temporary database. CSRF checking is off in tests except in the CSRF test.
