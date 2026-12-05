import sqlite3
from typing import Optional

from ..database.connection import fetch_all

SELECT_WITH_NAMES = """
    SELECT t.*, a.name AS account_name, c.name AS category_name, c.color AS category_color
    FROM transactions t JOIN accounts a ON a.id = t.account_id
    LEFT JOIN categories c ON c.id = t.category_id"""


def search(conn: sqlite3.Connection, month: Optional[str] = None, account_id: Optional[int] = None,
           category_id: Optional[int] = None, text: Optional[str] = None) -> list[dict]:
    filters = [
        ("substr(t.date, 1, 7) = ?", month),
        ("t.account_id = ?", account_id),
        ("t.category_id = ?", category_id),
        ("t.description LIKE ?", f"%{text}%" if text else None),
    ]
    active = [(clause, value) for clause, value in filters if value]
    where = " AND ".join(clause for clause, _ in active) or "1 = 1"
    return fetch_all(conn, f"{SELECT_WITH_NAMES} WHERE {where} ORDER BY t.date DESC, t.id DESC",
                     [value for _, value in active])


def create(conn: sqlite3.Connection, transaction: dict) -> int:
    return conn.execute("""INSERT INTO transactions (date, amount, type, description, account_id, category_id)
                           VALUES (:date, :amount, :type, :description, :account_id, :category_id)""",
                        transaction).lastrowid


def update(conn: sqlite3.Connection, transaction_id: int, transaction: dict) -> bool:
    return conn.execute("""UPDATE transactions SET date = :date, amount = :amount, type = :type,
                           description = :description, account_id = :account_id, category_id = :category_id
                           WHERE id = :id""", {**transaction, "id": transaction_id}).rowcount > 0


def delete(conn: sqlite3.Connection, transaction_id: int) -> None:
    conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))


def insert_imported(conn: sqlite3.Connection, account_id: int, entry: dict) -> bool:
    return conn.execute("""INSERT OR IGNORE INTO transactions
                           (date, amount, type, description, account_id, category_id, external_id)
                           VALUES (:date, :amount, :type, :description, :account_id, :category_id, :external_id)""",
                        {**entry, "account_id": account_id}).rowcount > 0


def imported_ids(conn: sqlite3.Connection, account_id: int) -> set[str]:
    rows = conn.execute("SELECT external_id FROM transactions WHERE account_id = ? AND external_id IS NOT NULL",
                        (account_id,))
    return {row[0] for row in rows}


def manual_keys(conn: sqlite3.Connection, account_id: int) -> set[tuple]:
    rows = conn.execute("SELECT date, amount, type FROM transactions WHERE account_id = ? AND external_id IS NULL",
                        (account_id,))
    return {tuple(row) for row in rows}


def uncategorized(conn: sqlite3.Connection) -> list[dict]:
    return fetch_all(conn, "SELECT id, description, type FROM transactions WHERE category_id IS NULL")


def set_categories(conn: sqlite3.Connection, categories_by_id: dict[int, int]) -> None:
    conn.executemany("UPDATE transactions SET category_id = ? WHERE id = ?",
                     [(category_id, transaction_id) for transaction_id, category_id in categories_by_id.items()])
