import sqlite3

from ..database.connection import fetch_all


def list_all(conn: sqlite3.Connection) -> list[dict]:
    return fetch_all(conn, "SELECT * FROM categories ORDER BY type, name")


def create(conn: sqlite3.Connection, category: dict) -> int:
    return conn.execute("""INSERT INTO categories (name, type, color, monthly_budget)
                           VALUES (:name, :type, :color, :monthly_budget)""", category).lastrowid


def update(conn: sqlite3.Connection, category_id: int, category: dict) -> bool:
    return conn.execute("""UPDATE categories SET name = :name, type = :type, color = :color,
                           monthly_budget = :monthly_budget WHERE id = :id""",
                        {**category, "id": category_id}).rowcount > 0


def delete(conn: sqlite3.Connection, category_id: int) -> None:
    conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
