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
