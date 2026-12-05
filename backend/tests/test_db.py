import sqlite3

import pytest

from backend import database
from backend.database import connection, seed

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


def test_first_run_creates_the_file_and_seeds_defaults(db_path):
    database.init()

    assert db_path.exists()
    assert count("categories") == len(seed.DEFAULT_CATEGORIES)
    assert count("accounts") == len(seed.DEFAULT_ACCOUNTS)


def test_init_is_idempotent(db_path):
    database.init()
    database.init()
    assert count("categories") == len(seed.DEFAULT_CATEGORIES)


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
