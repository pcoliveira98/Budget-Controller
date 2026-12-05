import sqlite3

from ..database.connection import fetch_all


def list_with_category(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return fetch_all(conn, """
        SELECT r.*, c.name AS category_name, c.color AS category_color, c.type AS category_type
        FROM rules r JOIN categories c ON c.id = r.category_id
        WHERE r.user_id = ?
        ORDER BY c.name, r.pattern""", (user_id,))


def list_for_matching(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return fetch_all(conn, """SELECT r.pattern, r.category_id, c.type AS category_type
                              FROM rules r JOIN categories c ON c.id = r.category_id
                              WHERE r.user_id = ?""", (user_id,))


def create(conn: sqlite3.Connection, user_id: int, rule: dict) -> int:
    return conn.execute("INSERT INTO rules (user_id, pattern, category_id) VALUES (:user_id, :pattern, :category_id)",
                        {**rule, "user_id": user_id}).lastrowid


def update(conn: sqlite3.Connection, user_id: int, rule_id: int, rule: dict) -> bool:
    return conn.execute("""UPDATE rules SET pattern = :pattern, category_id = :category_id
                           WHERE id = :id AND user_id = :user_id""",
                        {**rule, "id": rule_id, "user_id": user_id}).rowcount > 0


def delete(conn: sqlite3.Connection, user_id: int, rule_id: int) -> bool:
    return conn.execute("DELETE FROM rules WHERE id = ? AND user_id = ?", (rule_id, user_id)).rowcount > 0
