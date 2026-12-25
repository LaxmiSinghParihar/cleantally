# CleanTally

A simple expense-splitting web app (a Splitwise-style clone) built with Python and Flask.

## Features
- Sign up, then log in with your user ID or email
- Edit expenses, share a bill by link, invite friends by link
- Group owners can add people by name
- Public home page with a worked example
- Built-in "How it works" guide
- Light and dark themes; Inter and Lucide icons bundled with their licences
- Groups with invite codes; leaving is blocked while anything is unsettled
- Equal, percentage and exact splits, stored in integer cents
- Share-by-share settling and a "Settle up" view with the fewest payments
- One-on-one expenses outside groups
- Notifications with unread count

## Tech stack
Python 3.12+, Flask, SQLite (`sqlite3`, no ORM), Jinja2, plain CSS, pytest.

## Setup
```bash
git clone https://github.com/LaxmiSinghParihar/cleantally.git
cd cleantally
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then set SECRET_KEY
python run.py
```
Open http://127.0.0.1:5000.

## Tests
```bash
pytest
```

## Project structure
```
app/            factory, db, models (all SQL), auth
  routes/       HTTP handlers
  services/     splits, balances, expenses, groups, notify
  templates/    Jinja2 pages
  static/       style.css
tests/          pytest suite
docs/           documentation
schema.sql      database schema
run.py          development server
```

## Documentation
[Requirements](docs/REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Database](docs/DATABASE.md) · [Routes](docs/API_ROUTES.md) · [Testing](docs/TESTING.md) · [Deployment](docs/DEPLOYMENT.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License
MIT
