import sqlite3

from ..database.connection import fetch_all


def list_all(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return fetch_all(conn, "SELECT * FROM categories WHERE user_id = ? ORDER BY type, name", (user_id,))


def owned_ids(conn: sqlite3.Connection, user_id: int, category_ids: set[int]) -> set[int]:
    placeholders = ",".join("?" * len(category_ids))
    rows = conn.execute(f"SELECT id FROM categories WHERE user_id = ? AND id IN ({placeholders})",
                        (user_id, *category_ids))
    return {row[0] for row in rows}


def create(conn: sqlite3.Connection, user_id: int, category: dict) -> int:
    return conn.execute("""INSERT INTO categories (user_id, name, type, color, monthly_budget)
                           VALUES (:user_id, :name, :type, :color, :monthly_budget)""",
                        {**category, "user_id": user_id}).lastrowid


def update(conn: sqlite3.Connection, user_id: int, category_id: int, category: dict) -> bool:
    return conn.execute("""UPDATE categories SET name = :name, type = :type, color = :color,
                           monthly_budget = :monthly_budget WHERE id = :id AND user_id = :user_id""",
                        {**category, "id": category_id, "user_id": user_id}).rowcount > 0


def delete(conn: sqlite3.Connection, user_id: int, category_id: int) -> bool:
    sql = "DELETE FROM categories WHERE id = ? AND user_id = ?"
    return conn.execute(sql, (category_id, user_id)).rowcount > 0
