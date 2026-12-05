import sqlite3

OWNED_TABLES = ("accounts", "categories", "transactions", "rules")


def first_user_id(conn: sqlite3.Connection) -> int | None:
    return conn.execute("SELECT MIN(id) FROM users").fetchone()[0]


def claim_unowned(conn: sqlite3.Connection, user_id: int) -> int:
    """Hands data created before sign-in existed to a user. Returns how many rows were claimed."""
    return sum(conn.execute(f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL", (user_id,)).rowcount
               for table in OWNED_TABLES)
