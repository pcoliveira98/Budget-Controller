import sqlite3

from ..database.connection import fetch_all, fetch_one

OWNED_ROWS = {
    "accounts": "SELECT id, name, type, initial_balance, color, active FROM accounts WHERE user_id = ? ORDER BY id",
    "categories": "SELECT id, name, type, color, monthly_budget FROM categories WHERE user_id = ? ORDER BY id",
    "transactions": """SELECT id, date, amount, type, description, account_id, category_id, external_id, recurring_id,
                              created_at
                       FROM transactions WHERE user_id = ? ORDER BY date, id""",
    "recurring": """SELECT id, description, amount, type, account_id, category_id, frequency, start_date, end_date
                    FROM recurring WHERE user_id = ? ORDER BY id""",
    "rules": "SELECT id, pattern, category_id FROM rules WHERE user_id = ? ORDER BY id",
    "import_profiles": """SELECT p.account_id, p.mapping FROM import_profiles p JOIN accounts a ON a.id = p.account_id
                          WHERE a.user_id = ? ORDER BY p.account_id""",
}


def user(conn: sqlite3.Connection, user_id: int) -> dict | None:
    return fetch_one(conn, "SELECT email, created_at FROM users WHERE id = ?", (user_id,))


def owned_rows(conn: sqlite3.Connection, user_id: int) -> dict[str, list[dict]]:
    return {name: fetch_all(conn, sql, (user_id,)) for name, sql in OWNED_ROWS.items()}
