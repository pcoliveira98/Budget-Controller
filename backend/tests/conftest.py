import base64
import os
import tempfile

import pytest

os.environ.setdefault("DATABASE_PATH", os.path.join(tempfile.mkdtemp(), "bootstrap.db"))
os.environ.setdefault("JWT_SECRET", "test-secret-that-is-long-enough-for-hs256")
os.environ.setdefault("ALLOWED_EMAILS", "*")

from fastapi.testclient import TestClient  # noqa: E402

from backend import database  # noqa: E402
from backend.database import connection  # noqa: E402
from backend.main import app  # noqa: E402
from backend.services import auth  # noqa: E402

OWNER = {"email": "owner@example.com", "password": "owner-password"}


@pytest.fixture
def anonymous_client(tmp_path, monkeypatch):
    monkeypatch.setattr(connection, "DB_PATH", tmp_path / "test.db")
    database.init()
    for throttle in auth.THROTTLES:
        throttle.clear()
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


@pytest.fixture
def client(anonymous_client):
    response = anonymous_client.post("/api/auth/register", json=OWNER)
    anonymous_client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return anonymous_client


@pytest.fixture
def make_account(client):
    def make(name="Test bank", initial_balance=0, **fields):
        response = client.post("/api/accounts", json={"name": name, "initial_balance": initial_balance, **fields})
        assert response.status_code == 201
        return response.json()["id"]
    return make


@pytest.fixture
def make_category(client):
    def make(name="Test category", type="expense", **fields):
        response = client.post("/api/categories", json={"name": name, "type": type, **fields})
        assert response.status_code == 201
        return response.json()["id"]
    return make


@pytest.fixture
def make_transaction(client):
    def make(account_id, amount, type="expense", date="2026-03-10", description="", category_id=None):
        response = client.post("/api/transactions", json={
            "account_id": account_id, "amount": amount, "type": type, "date": date,
            "description": description, "category_id": category_id,
        })
        assert response.status_code == 201
        return response.json()["id"]
    return make


@pytest.fixture
def preview(client):
    def send(account_id, text, filename="statement.ofx", mapping=None, encoding="utf-8"):
        content = base64.b64encode(text.encode(encoding)).decode()
        return client.post("/api/import/preview", json={
            "account_id": account_id, "filename": filename, "content": content, "mapping": mapping,
        })
    return send


@pytest.fixture
def other_client(client):
    """A second signed-in user sharing the same database as `client`."""
    with TestClient(app, base_url="https://testserver") as other:
        response = other.post("/api/auth/register", json={"email": "other@example.com", "password": "other-password"})
        other.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
        yield other
