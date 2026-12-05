import sqlite3

from ..database.connection import fetch_all


def list_with_category(conn: sqlite3.Connection) -> list[dict]:
    return fetch_all(conn, """
        SELECT r.*, c.name AS category_name, c.color AS category_color, c.type AS category_type
        FROM rules r JOIN categories c ON c.id = r.category_id
        ORDER BY c.name, r.pattern""")


def list_for_matching(conn: sqlite3.Connection) -> list[dict]:
    return fetch_all(conn, """SELECT r.pattern, r.category_id, c.type AS category_type
                              FROM rules r JOIN categories c ON c.id = r.category_id""")


def create(conn: sqlite3.Connection, rule: dict) -> int:
    return conn.execute("INSERT INTO rules (pattern, category_id) VALUES (:pattern, :category_id)", rule).lastrowid


def update(conn: sqlite3.Connection, rule_id: int, rule: dict) -> bool:
    return conn.execute("UPDATE rules SET pattern = :pattern, category_id = :category_id WHERE id = :id",
                        {**rule, "id": rule_id}).rowcount > 0


def delete(conn: sqlite3.Connection, rule_id: int) -> None:
    conn.execute("DELETE FROM rules WHERE id = ?", (rule_id,))
