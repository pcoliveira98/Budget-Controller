import sqlite3

import pytest

from fastapi.testclient import TestClient

from backend import database
from backend.database import connection, seed
from backend.main import app

OLD_SCHEMA = """
CREATE TABLE accounts (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, type TEXT NOT NULL DEFAULT 'checking',
    initial_balance INTEGER NOT NULL DEFAULT 0, color TEXT NOT NULL DEFAULT '#4f7cff', active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, type TEXT NOT NULL,
    color TEXT NOT NULL DEFAULT '#888888', monthly_budget INTEGER);
CREATE TABLE transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, amount INTEGER NOT NULL,
    type TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', account_id INTEGER NOT NULL REFERENCES accounts(id),
    category_id INTEGER REFERENCES categories(id), created_at TEXT NOT NULL DEFAULT (datetime('now','localtime')));
INSERT INTO accounts (name) VALUES ('My bank');
INSERT INTO categories (name, type) VALUES ('My category', 'expense');
INSERT INTO transactions (date, amount, type, account_id) VALUES ('2026-01-01', 100, 'expense', 1);
"""


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "nested" / "finance.db"
    monkeypatch.setattr(connection, "DB_PATH", path)
    return path


def count(table):
    with connection.connect() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_first_run_creates_the_file_without_any_shared_data(db_path):
    database.init()
    database.init()

    assert db_path.exists()
    assert count("categories") == count("accounts") == 0


def test_migrates_an_existing_database_keeping_user_data(db_path):
    db_path.parent.mkdir()
    with sqlite3.connect(db_path) as conn:
        conn.executescript(OLD_SCHEMA)

    database.init()

    with connection.connect() as conn:
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(transactions)")}
        assert "external_id" in columns
        assert [r["name"] for r in conn.execute("SELECT name FROM accounts")] == ["My bank"]
        assert count("categories") == 1
        assert count("transactions") == 1


def test_external_id_is_unique_per_account(db_path):
    database.init()
    with connection.connect() as conn:
        conn.execute("INSERT INTO accounts (name) VALUES ('Bank')")
    insert = "INSERT INTO transactions (date, amount, type, account_id, external_id) VALUES ('2026-01-01', 1, 'expense', 1, ?)"
    with connection.connect() as conn:
        conn.execute(insert, ("ofx:1",))
        conn.execute(insert, (None,))
        conn.execute(insert, (None,))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(insert, ("ofx:1",))


def test_foreign_keys_are_enforced(db_path):
    database.init()
    with connection.connect() as conn, pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO transactions (date, amount, type, account_id) VALUES ('2026-01-01', 1, 'expense', 999)")


def sign_up(client, email):
    response = client.post("/api/auth/register", json={"email": email, "password": "long-enough"})
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return response.json()["user"]["id"]


def names(client, path):
    return [item.get("name", item.get("description")) for item in client.get(path).json()]


def test_first_user_takes_over_data_from_before_sign_in_and_others_start_fresh(db_path):
    db_path.parent.mkdir()
    with sqlite3.connect(db_path) as conn:
        conn.executescript(OLD_SCHEMA)
    database.init()

    with TestClient(app, base_url="https://testserver") as first, TestClient(app, base_url="https://testserver") as second:
        sign_up(first, "first@example.com")
        sign_up(second, "second@example.com")

        assert names(first, "/api/accounts") == ["My bank"]
        assert names(first, "/api/categories") == ["My category"]
        assert len(first.get("/api/transactions").json()) == 1
        assert names(second, "/api/accounts") == [name for name, *_ in seed.DEFAULT_ACCOUNTS]
        assert second.get("/api/transactions").json() == []


def test_startup_hands_unowned_data_to_the_existing_user(db_path):
    database.init()
    with connection.connect() as conn:
        conn.execute("INSERT INTO users (email) VALUES ('first@example.com')")
        conn.execute("INSERT INTO accounts (name) VALUES ('Old bank')")

    database.init()

    with connection.connect() as conn:
        assert conn.execute("SELECT user_id FROM accounts").fetchone()[0] == 1


def test_rows_without_an_owner_stay_hidden(db_path):
    database.init()
    with TestClient(app, base_url="https://testserver") as client:
        sign_up(client, "first@example.com")
        with connection.connect() as conn:
            conn.execute("INSERT INTO accounts (name) VALUES ('Orphan')")
        assert "Orphan" not in names(client, "/api/accounts")
