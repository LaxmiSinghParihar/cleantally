import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "SECRET_KEY": "test", "CSRF_ENABLED": False,
                       "DATABASE_PATH": str(tmp_path / "test.db")})


def signup(client, user_id, **extra):
    data = {"user_id": user_id, "display_name": user_id.title(), "email": f"{user_id}@example.com",
            "password": "password123", "confirm_password": "password123", "agree": "yes", **extra}
    return client.post("/signup", data=data, follow_redirects=True)


def login(client, user_id, password="password123"):
    return client.post("/login", data={"user_id": user_id, "password": password},
                       follow_redirects=True)


def make_client(app, user_id):
    client = app.test_client()
    signup(client, user_id)
    login(client, user_id)
    return client


@pytest.fixture
def alice(app):
    return make_client(app, "alice")  # user pk 1


@pytest.fixture
def bob(app, alice):
    return make_client(app, "bob")  # user pk 2


def make_group(app, owner, *others):
    """Create group 1 owned by owner and have the others join it."""
    owner.post("/groups", data={"name": "Trip"})
    with app.app_context():
        from app import models
        code = models.group_by_id(1)["invite_code"]
    for client in others:
        client.post("/groups/join", data={"code": code})
    return code
