import sqlite3

from ..database.connection import fetch_all

FIELDS = "name, type, initial_balance, color, active"


def list_with_balance(conn: sqlite3.Connection) -> list[dict]:
    return fetch_all(conn, """
        SELECT a.*, a.initial_balance + COALESCE(SUM(
            CASE WHEN t.type = 'income' THEN t.amount ELSE -t.amount END), 0) AS balance
        FROM accounts a LEFT JOIN transactions t ON t.account_id = a.id
        GROUP BY a.id ORDER BY a.active DESC, a.name""")


def create(conn: sqlite3.Connection, account: dict) -> int:
    return conn.execute(f"INSERT INTO accounts ({FIELDS}) VALUES (:name, :type, :initial_balance, :color, :active)",
                        account).lastrowid


def update(conn: sqlite3.Connection, account_id: int, account: dict) -> bool:
    return conn.execute("""UPDATE accounts SET name = :name, type = :type, initial_balance = :initial_balance,
                           color = :color, active = :active WHERE id = :id""",
                        {**account, "id": account_id}).rowcount > 0


def delete(conn: sqlite3.Connection, account_id: int) -> None:
    conn.execute("DELETE FROM accounts WHERE id = ?", (account_id,))


def has_transactions(conn: sqlite3.Connection, account_id: int) -> bool:
    return conn.execute("SELECT 1 FROM transactions WHERE account_id = ? LIMIT 1", (account_id,)).fetchone() is not None
