# Architecture

```
routes (HTTP)  ->  services (rules, transactions)  ->  models (all SQL)  ->  SQLite
                   splits.py and balances.py are pure functions
```

- `app/__init__.py`: application factory, CSRF check, `money` filter.
- `app/auth.py`: accounts and `login_required`.
- `app/services/`: splits, balances, notify, expenses, groups.

## ER diagram

```mermaid
erDiagram
    users ||--o{ group_members : joins
    groups ||--o{ group_members : has
    groups |o--o{ expenses : contains
    users ||--o{ expenses : pays
    expenses ||--|{ expense_shares : "split into"
    users ||--o{ expense_shares : owes
    users ||--o{ notifications : receives
    users {
        int id PK
        text user_id UK
        text display_name
        text email UK
        text password_hash
        int is_guest
    }
    groups {
        int id PK
        text name
        text invite_code UK
        int owner_id FK
    }
    group_members {
        int group_id PK, FK
        int user_id PK, FK
    }
    expenses {
        int id PK
        int group_id FK "nullable"
        text description
        int amount_cents
        int paid_by FK
        text split_type
        int created_by FK
        text share_token UK
        text created_at
    }
    expense_shares {
        int id PK
        int expense_id FK
        int user_id FK
        int share_cents
        int settled
        text input_value
    }
    notifications {
        int id PK
        int user_id FK
        text message
        text kind
        text title
        int group_id FK
        int is_read
        text created_at
    }
```
