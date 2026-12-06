import sqlite3
from typing import Optional

from ..database.connection import fetch_all
from .filters import entry_filters

SELECT_WITH_NAMES = """
    SELECT t.*, a.name AS account_name, c.name AS category_name, c.color AS category_color
    FROM transactions t JOIN accounts a ON a.id = t.account_id
    LEFT JOIN categories c ON c.id = t.category_id"""

FIELDS = ":date, :amount, :type, :description, :account_id, :category_id"


def search(conn: sqlite3.Connection, user_id: int, month: Optional[str] = None, account_id: Optional[int] = None,
           category_id: Optional[int] = None, text: Optional[str] = None) -> list[dict]:
    where, params = entry_filters("t", user_id, account_id, category_id, text)
    if month:
        where += " AND substr(t.date, 1, 7) = ?"
        params.append(month)
    return fetch_all(conn, f"{SELECT_WITH_NAMES} WHERE {where} ORDER BY t.date DESC, t.id DESC", params)


def create(conn: sqlite3.Connection, user_id: int, transaction: dict) -> int:
    return conn.execute(f"""INSERT INTO transactions (date, amount, type, description, account_id, category_id, user_id)
                            VALUES ({FIELDS}, :user_id)""", {**transaction, "user_id": user_id}).lastrowid


def update(conn: sqlite3.Connection, user_id: int, transaction_id: int, transaction: dict) -> bool:
    return conn.execute("""UPDATE transactions SET date = :date, amount = :amount, type = :type,
                           description = :description, account_id = :account_id, category_id = :category_id
                           WHERE id = :id AND user_id = :user_id""",
                        {**transaction, "id": transaction_id, "user_id": user_id}).rowcount > 0


def delete(conn: sqlite3.Connection, user_id: int, transaction_id: int) -> bool:
    sql = "DELETE FROM transactions WHERE id = ? AND user_id = ?"
    return conn.execute(sql, (transaction_id, user_id)).rowcount > 0


def insert_imported(conn: sqlite3.Connection, user_id: int, account_id: int, entry: dict) -> bool:
    return conn.execute(f"""INSERT OR IGNORE INTO transactions
                            (date, amount, type, description, account_id, category_id, external_id, user_id)
                            VALUES ({FIELDS}, :external_id, :user_id)""",
                        {**entry, "account_id": account_id, "user_id": user_id}).rowcount > 0


def insert_recurring(conn: sqlite3.Connection, user_id: int, recurring: dict, day: str) -> bool:
    return conn.execute(f"""INSERT OR IGNORE INTO transactions
                            (date, amount, type, description, account_id, category_id, recurring_id, user_id)
                            VALUES ({FIELDS}, :recurring_id, :user_id)""",
                        {**recurring, "date": day, "recurring_id": recurring["id"], "user_id": user_id}).rowcount > 0


def update_recurring_entries(conn: sqlite3.Connection, user_id: int, recurring_id: int, recurring: dict,
                             since: str) -> int:
    return conn.execute("""UPDATE transactions SET amount = :amount, type = :type, description = :description,
                           account_id = :account_id, category_id = :category_id
                           WHERE recurring_id = :recurring_id AND user_id = :user_id AND date >= :since""",
                        {**recurring, "recurring_id": recurring_id, "user_id": user_id, "since": since}).rowcount


def unmatched_recurring(conn: sqlite3.Connection, account_id: int, first: str, last: str) -> list[dict]:
    """Entries created by recurrences that no statement line has replaced yet."""
    return fetch_all(conn, """SELECT id, date, amount, type, description, category_id FROM transactions
                              WHERE account_id = ? AND recurring_id IS NOT NULL AND external_id IS NULL
                              AND date BETWEEN ? AND ? ORDER BY date, id""", (account_id, first, last))


def reconcile(conn: sqlite3.Connection, user_id: int, account_id: int, entry: dict) -> bool:
    """Gives a recurring entry the statement's amount, date and id. The date stays when the recurrence
    already has an entry on the new one."""
    return conn.execute("""
        UPDATE transactions SET amount = :amount, category_id = :category_id, external_id = :external_id,
            date = CASE WHEN EXISTS (SELECT 1 FROM transactions o WHERE o.recurring_id = transactions.recurring_id
                                     AND o.date = :date AND o.id <> transactions.id) THEN date ELSE :date END
        WHERE id = :replaces_id AND user_id = :user_id AND account_id = :account_id AND type = :type
          AND recurring_id IS NOT NULL AND external_id IS NULL
          AND NOT EXISTS (SELECT 1 FROM transactions d WHERE d.account_id = :account_id
                          AND d.external_id = :external_id)""",
                        {**entry, "user_id": user_id, "account_id": account_id}).rowcount > 0


def imported_ids(conn: sqlite3.Connection, account_id: int) -> set[str]:
    rows = conn.execute("SELECT external_id FROM transactions WHERE account_id = ? AND external_id IS NOT NULL",
                        (account_id,))
    return {row[0] for row in rows}


def manual_keys(conn: sqlite3.Connection, account_id: int) -> set[tuple]:
    rows = conn.execute("SELECT date, amount, type FROM transactions WHERE account_id = ? AND external_id IS NULL",
                        (account_id,))
    return {tuple(row) for row in rows}


def uncategorized(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    sql = "SELECT id, description, type FROM transactions WHERE user_id = ? AND category_id IS NULL"
    return fetch_all(conn, sql, (user_id,))


def set_categories(conn: sqlite3.Connection, categories_by_id: dict[int, int]) -> None:
    conn.executemany("UPDATE transactions SET category_id = ? WHERE id = ?",
                     [(category_id, transaction_id) for transaction_id, category_id in categories_by_id.items()])
