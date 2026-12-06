"""People can take a copy of their data and erase their account, as LGPD requires."""
from contextlib import closing

import pytest

from backend.database import connection
from backend.database.seed import DEFAULT_ACCOUNTS
from backend.services.auth import TOO_MANY_ATTEMPTS, WRONG_PASSWORD

OWNER = {"email": "owner@example.com", "password": "owner-password"}
MAPPING = {"date_column": 0, "description_column": 1, "amount_column": 2}
TABLES_WITH_OWNER = ("accounts", "categories", "transactions", "rules", "recurring", "sessions")


def create(client, path, body):
    response = client.post(path, json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def fill(client, name):
    account = create(client, "/api/accounts", {"name": f"{name} bank", "initial_balance": 1234})
    category = create(client, "/api/categories", {"name": f"{name} category", "type": "expense",
                                                  "monthly_budget": 50000})
    transaction = create(client, "/api/transactions", {
        "account_id": account, "category_id": category, "amount": 1999, "type": "expense",
        "date": "2026-03-10", "description": f"{name} lunch"})
    rule = create(client, "/api/rules", {"pattern": f"{name} lunch", "category_id": category})
    recurring = create(client, "/api/recurring", {
        "account_id": account, "category_id": category, "amount": 5000, "type": "expense",
        "description": f"{name} gym", "frequency": "monthly", "start_date": "2099-01-01"})
    assert client.post("/api/import/commit", json={"account_id": account, "entries": [],
                                                   "mapping": MAPPING}).status_code == 200
    return {"account": account, "category": category, "transaction": transaction, "rule": rule,
            "recurring": recurring}


def delete_account(client, password=OWNER["password"]):
    return client.request("DELETE", "/api/user", json={"password": password})


def count(sql, params=()):
    with closing(connection.connect()) as conn:
        return conn.execute(sql, params).fetchone()[0]


def rows_owned_by(user_id):
    owned = {table: count(f"SELECT COUNT(*) FROM {table} WHERE user_id = ?", (user_id,))
             for table in TABLES_WITH_OWNER}
    owned["import_profiles"] = count("""SELECT COUNT(*) FROM import_profiles p
                                        JOIN accounts a ON a.id = p.account_id WHERE a.user_id = ?""", (user_id,))
    owned["refresh_tokens"] = count("""SELECT COUNT(*) FROM refresh_tokens t
                                       JOIN sessions s ON s.id = t.session_id WHERE s.user_id = ?""", (user_id,))
    owned["users"] = count("SELECT COUNT(*) FROM users WHERE id = ?", (user_id,))
    return owned


@pytest.fixture
def mine(client):
    return fill(client, "Mine")


@pytest.fixture
def theirs(other_client):
    return fill(other_client, "Theirs")


class TestExport:
    def test_includes_everything_the_user_owns(self, client, mine, theirs):
        data = client.get("/api/user/export").json()

        assert data["user"]["email"] == OWNER["email"]
        assert data["amounts_in"] == "cents"
        assert data["exported_at"].startswith("20")
        account = next(a for a in data["accounts"] if a["id"] == mine["account"])
        assert account == {"id": mine["account"], "name": "Mine bank", "type": "checking",
                           "initial_balance": 1234, "color": "#4f7cff", "active": 1}
        assert {a["name"] for a in data["accounts"]} == {"Mine bank", *(name for name, *_ in DEFAULT_ACCOUNTS)}
        assert any(c["name"] == "Mine category" and c["monthly_budget"] == 50000 for c in data["categories"])
        [transaction] = data["transactions"]
        assert transaction["amount"] == 1999
        assert transaction["description"] == "Mine lunch"
        assert transaction["category_id"] == mine["category"]
        assert data["rules"] == [{"id": mine["rule"], "pattern": "Mine lunch", "category_id": mine["category"]}]
        assert data["import_profiles"] == [{"account_id": mine["account"], "mapping": MAPPING}]
        assert data["recurring"] == [{"id": mine["recurring"], "description": "Mine gym", "amount": 5000,
                                      "type": "expense", "account_id": mine["account"],
                                      "category_id": mine["category"], "frequency": "monthly",
                                      "start_date": "2099-01-01", "end_date": None}]

    def test_leaves_out_other_users_and_secrets(self, client, mine, theirs):
        exported = client.get("/api/user/export").text

        assert "Theirs" not in exported
        assert "other@example.com" not in exported
        for secret in ("password", "argon2", "user_id", "token", "session"):
            assert secret not in exported

    def test_requires_a_session(self, anonymous_client):
        assert anonymous_client.get("/api/user/export").status_code == 401


class TestDeleteAccount:
    def test_erases_every_row_the_user_owns(self, client, mine, theirs):
        user_id = count("SELECT id FROM users WHERE email = ?", (OWNER["email"],))
        other_id = count("SELECT id FROM users WHERE email = 'other@example.com'")
        assert all(rows_owned_by(user_id).values())
        others_before = rows_owned_by(other_id)

        response = delete_account(client)

        assert response.status_code == 200
        assert not any(rows_owned_by(user_id).values())
        assert rows_owned_by(other_id) == others_before

    def test_ends_every_session_and_clears_the_cookie(self, client, mine):
        refresh_token = client.cookies["refresh_token"]

        response = delete_account(client)

        assert 'refresh_token=""' in response.headers["set-cookie"]
        assert client.get("/api/accounts").status_code == 401
        client.cookies.clear()
        response = client.post("/api/auth/refresh", headers={"Cookie": f"refresh_token={refresh_token}"})
        assert response.status_code == 401
        assert client.post("/api/auth/login", json=OWNER).status_code == 401

    def test_the_email_can_sign_up_again_from_scratch(self, client, mine):
        delete_account(client)

        response = client.post("/api/auth/register", json=OWNER)
        assert response.status_code == 201
        client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
        assert [a["name"] for a in client.get("/api/accounts").json()] == [name for name, *_ in DEFAULT_ACCOUNTS]
        assert client.get("/api/transactions").json() == []

    def test_requires_the_current_password(self, client, mine):
        before = client.get("/api/user/export").json()

        response = delete_account(client, "wrong-password")

        assert response.status_code == 403
        assert response.json()["detail"] == WRONG_PASSWORD
        after = client.get("/api/user/export").json()
        assert {**after, "exported_at": None} == {**before, "exported_at": None}

    def test_stops_guessing_the_password_after_five_failures(self, client, mine):
        for _ in range(5):
            assert delete_account(client, "wrong-password").status_code == 403

        response = delete_account(client)
        assert response.status_code == 429
        assert response.json()["detail"] == TOO_MANY_ATTEMPTS
        assert client.get("/api/accounts").status_code == 200

    @pytest.mark.parametrize("body", [{}, {"password": "x" * 129}])
    def test_validates_the_body(self, client, body):
        assert client.request("DELETE", "/api/user", json=body).status_code == 422
        assert client.get("/api/accounts").status_code == 200

    def test_requires_a_session(self, anonymous_client):
        assert delete_account(anonymous_client).status_code == 401
