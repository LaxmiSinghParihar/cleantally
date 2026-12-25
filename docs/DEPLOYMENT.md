# Deployment

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Dashboards change over time; check each host's current documentation if a step differs.

## PythonAnywhere
1. In a Bash console:
   ```bash
   git clone https://github.com/LaxmiSinghParihar/cleantally.git
   cd cleantally
   python3.12 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
2. Web tab: add a new web app, "Manual configuration", Python 3.12. Set the virtualenv to `/home/YOURNAME/cleantally/.venv`.
3. Edit the WSGI file:
   ```python
   import os, sys
   sys.path.insert(0, "/home/YOURNAME/cleantally")
   os.environ["SECRET_KEY"] = "paste-your-key"
   os.environ["DATABASE_PATH"] = "/home/YOURNAME/cleantally/cleantally.db"
   os.environ["SESSION_COOKIE_SECURE"] = "1"
   os.environ["CONTACT_NAME"] = "Grievance officer name"
   os.environ["CONTACT_EMAIL"] = "public-contact@example.com"
   from app import create_app
   application = create_app()
   ```
4. Enable "Force HTTPS" and reload.

## Render
1. New Web Service from the GitHub repository.
2. Build command: `pip install -r requirements.txt`
3. Start command: `gunicorn "app:create_app()"`
4. Environment: `PYTHON_VERSION` (a full 3.12.x version), `SECRET_KEY`, `SESSION_COOKIE_SECURE=1`, `DATABASE_PATH=/var/data/cleantally.db`.
5. Add a persistent disk mounted at `/var/data` (a paid feature). Without one, set `DATABASE_PATH=cleantally.db`; all data is then lost on each redeploy or restart.
