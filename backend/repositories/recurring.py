import sqlite3
from typing import Optional

from ..database.connection import fetch_all
from .filters import entry_filters

FIELDS = ":description, :amount, :type, :account_id, :category_id, :frequency, :start_date, :end_date"


def list_all(conn: sqlite3.Connection, user_id: int, account_id: Optional[int] = None,
             category_id: Optional[int] = None, text: Optional[str] = None) -> list[dict]:
    where, params = entry_filters("r", user_id, account_id, category_id, text)
    return fetch_all(conn, f"""
        SELECT r.*, a.name AS account_name, c.name AS category_name, c.color AS category_color,
               (SELECT MAX(t.date) FROM transactions t WHERE t.recurring_id = r.id) AS last_entry_date
        FROM recurring r JOIN accounts a ON a.id = r.account_id
        LEFT JOIN categories c ON c.id = r.category_id
        WHERE {where}
        ORDER BY r.description, r.id""", params)


def create(conn: sqlite3.Connection, user_id: int, recurring: dict) -> int:
    return conn.execute(f"""INSERT INTO recurring (description, amount, type, account_id, category_id, frequency,
                                                   start_date, end_date, user_id)
                            VALUES ({FIELDS}, :user_id)""", {**recurring, "user_id": user_id}).lastrowid


def update(conn: sqlite3.Connection, user_id: int, recurring_id: int, recurring: dict) -> bool:
    return conn.execute("""UPDATE recurring SET description = :description, amount = :amount, type = :type,
                           account_id = :account_id, category_id = :category_id, frequency = :frequency,
                           start_date = :start_date, end_date = :end_date
                           WHERE id = :id AND user_id = :user_id""",
                        {**recurring, "id": recurring_id, "user_id": user_id}).rowcount > 0


def delete(conn: sqlite3.Connection, user_id: int, recurring_id: int) -> bool:
    sql = "DELETE FROM recurring WHERE id = ? AND user_id = ?"
    return conn.execute(sql, (recurring_id, user_id)).rowcount > 0


def due(conn: sqlite3.Connection, user_id: int, today: str) -> list[dict]:
    return fetch_all(conn, """SELECT * FROM recurring WHERE user_id = ? AND start_date <= ?
                              AND (generated_until IS NULL OR generated_until < ?)""", (user_id, today, today))


def mark_generated(conn: sqlite3.Connection, recurring_id: int, until: str) -> None:
    conn.execute("UPDATE recurring SET generated_until = ? WHERE id = ?", (until, recurring_id))


def uses_account(conn: sqlite3.Connection, account_id: int) -> bool:
    return conn.execute("SELECT 1 FROM recurring WHERE account_id = ? LIMIT 1", (account_id,)).fetchone() is not None
