import sqlite3

from ..database.connection import fetch_all

FIELDS = "user_id, name, type, initial_balance, color, active"


def list_with_balance(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return fetch_all(conn, """
        SELECT a.*, a.initial_balance + COALESCE(SUM(
            CASE WHEN t.type = 'income' THEN t.amount ELSE -t.amount END), 0) AS balance
        FROM accounts a LEFT JOIN transactions t ON t.account_id = a.id
        WHERE a.user_id = ?
        GROUP BY a.id ORDER BY a.active DESC, a.name""", (user_id,))


def exists(conn: sqlite3.Connection, user_id: int, account_id: int) -> bool:
    sql = "SELECT 1 FROM accounts WHERE id = ? AND user_id = ?"
    return conn.execute(sql, (account_id, user_id)).fetchone() is not None


def create(conn: sqlite3.Connection, user_id: int, account: dict) -> int:
    return conn.execute(f"""INSERT INTO accounts ({FIELDS})
                            VALUES (:user_id, :name, :type, :initial_balance, :color, :active)""",
                        {**account, "user_id": user_id}).lastrowid


def update(conn: sqlite3.Connection, user_id: int, account_id: int, account: dict) -> bool:
    return conn.execute("""UPDATE accounts SET name = :name, type = :type, initial_balance = :initial_balance,
                           color = :color, active = :active WHERE id = :id AND user_id = :user_id""",
                        {**account, "id": account_id, "user_id": user_id}).rowcount > 0


def delete(conn: sqlite3.Connection, user_id: int, account_id: int) -> None:
    conn.execute("DELETE FROM accounts WHERE id = ? AND user_id = ?", (account_id, user_id))


def has_transactions(conn: sqlite3.Connection, account_id: int) -> bool:
    return conn.execute("SELECT 1 FROM transactions WHERE account_id = ? LIMIT 1", (account_id,)).fetchone() is not None
