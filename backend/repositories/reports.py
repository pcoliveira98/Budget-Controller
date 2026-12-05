import sqlite3

from ..database.connection import fetch_all, fetch_one


def month_totals(conn: sqlite3.Connection, user_id: int, month: str) -> dict:
    return fetch_one(conn, """
        SELECT COALESCE(SUM(CASE WHEN type = 'income' THEN amount END), 0) AS income,
               COALESCE(SUM(CASE WHEN type = 'expense' THEN amount END), 0) AS expenses
        FROM transactions WHERE user_id = ? AND substr(date, 1, 7) = ?""", (user_id, month))


def expenses_by_category(conn: sqlite3.Connection, user_id: int, month: str) -> list[dict]:
    return fetch_all(conn, """
        SELECT COALESCE(c.name, 'Sem categoria') AS name, COALESCE(c.color, '#a1a1aa') AS color,
               SUM(t.amount) AS total
        FROM transactions t LEFT JOIN categories c ON c.id = t.category_id
        WHERE t.user_id = ? AND t.type = 'expense' AND substr(t.date, 1, 7) = ?
        GROUP BY c.id ORDER BY total DESC""", (user_id, month))


def monthly_history(conn: sqlite3.Connection, user_id: int, until_month: str, months: int) -> list[dict]:
    rows = fetch_all(conn, """
        SELECT substr(date, 1, 7) AS month,
               SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) AS income,
               SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) AS expenses
        FROM transactions WHERE user_id = ? AND substr(date, 1, 7) <= ?
        GROUP BY 1 ORDER BY 1 DESC LIMIT ?""", (user_id, until_month, months))
    return rows[::-1]


def top_expenses(conn: sqlite3.Connection, user_id: int, month: str, limit: int) -> list[dict]:
    return fetch_all(conn, """
        SELECT t.date, t.description, t.amount, c.name AS category_name
        FROM transactions t LEFT JOIN categories c ON c.id = t.category_id
        WHERE t.user_id = ? AND t.type = 'expense' AND substr(t.date, 1, 7) = ?
        ORDER BY t.amount DESC LIMIT ?""", (user_id, month, limit))


def net_worth(conn: sqlite3.Connection, user_id: int) -> int:
    return conn.execute("""
        SELECT (SELECT COALESCE(SUM(initial_balance), 0) FROM accounts WHERE user_id = :user) +
               (SELECT COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE -amount END), 0)
                FROM transactions WHERE user_id = :user)
        """, {"user": user_id}).fetchone()[0]
