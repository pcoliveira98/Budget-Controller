import sqlite3

from ..database.connection import fetch_one


def create(conn: sqlite3.Connection, user_id: int, now: int) -> int:
    return conn.execute("INSERT INTO sessions (user_id, created_at) VALUES (?, ?)", (user_id, now)).lastrowid


def is_active(conn: sqlite3.Connection, session_id: int, user_id: int) -> bool:
    sql = "SELECT 1 FROM sessions WHERE id = ? AND user_id = ? AND revoked_at IS NULL"
    return conn.execute(sql, (session_id, user_id)).fetchone() is not None


def revoke(conn: sqlite3.Connection, session_id: int, now: int) -> None:
    conn.execute("UPDATE sessions SET revoked_at = ? WHERE id = ? AND revoked_at IS NULL", (now, session_id))


def add_refresh_token(conn: sqlite3.Connection, session_id: int, token_hash: str, expires_at: int) -> None:
    conn.execute("INSERT INTO refresh_tokens (token_hash, session_id, expires_at) VALUES (?, ?, ?)",
                 (token_hash, session_id, expires_at))


def find_refresh_token(conn: sqlite3.Connection, token_hash: str) -> dict | None:
    return fetch_one(conn, """
        SELECT t.session_id, t.expires_at, s.user_id, s.revoked_at
        FROM refresh_tokens t JOIN sessions s ON s.id = t.session_id
        WHERE t.token_hash = ?""", (token_hash,))


def mark_used(conn: sqlite3.Connection, token_hash: str, now: int) -> bool:
    """Returns False when the token was already used, which means it was replayed."""
    sql = "UPDATE refresh_tokens SET used_at = ? WHERE token_hash = ? AND used_at IS NULL"
    return conn.execute(sql, (now, token_hash)).rowcount == 1


def delete_expired_tokens(conn: sqlite3.Connection, now: int) -> None:
    conn.execute("DELETE FROM refresh_tokens WHERE expires_at <= ?", (now,))
