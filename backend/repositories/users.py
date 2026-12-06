import sqlite3

from ..database.connection import fetch_one


def get(conn: sqlite3.Connection, user_id: int) -> dict | None:
    return fetch_one(conn, "SELECT id, email FROM users WHERE id = ?", (user_id,))


def get_by_email(conn: sqlite3.Connection, email: str) -> dict | None:
    return fetch_one(conn, "SELECT id, email, password_hash FROM users WHERE email = ?", (email,))


def create(conn: sqlite3.Connection, email: str, password_hash: str) -> int:
    return conn.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", (email, password_hash)).lastrowid


def count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]


def delete(conn: sqlite3.Connection, user_id: int) -> None:
    """ON DELETE CASCADE removes everything else the user owns. Transactions go first because they block
    deleting their account, so the result does not depend on the order SQLite runs the cascades in."""
    conn.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
