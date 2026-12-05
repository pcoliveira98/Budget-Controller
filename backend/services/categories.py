import sqlite3

from ..errors import NotFoundError
from ..repositories import categories as repository


def list_categories(conn: sqlite3.Connection) -> list[dict]:
    return repository.list_all(conn)


def create_category(conn: sqlite3.Connection, category: dict) -> int:
    return repository.create(conn, category)


def update_category(conn: sqlite3.Connection, category_id: int, category: dict) -> None:
    if not repository.update(conn, category_id, category):
        raise NotFoundError("Categoria não encontrada")


def delete_category(conn: sqlite3.Connection, category_id: int) -> None:
    repository.delete(conn, category_id)
