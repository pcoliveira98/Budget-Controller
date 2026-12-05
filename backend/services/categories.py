import sqlite3

from ..errors import NotFoundError
from ..repositories import categories as repository

NOT_FOUND = "Categoria não encontrada"


def list_categories(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return repository.list_all(conn, user_id)


def create_category(conn: sqlite3.Connection, user_id: int, category: dict) -> int:
    return repository.create(conn, user_id, category)


def update_category(conn: sqlite3.Connection, user_id: int, category_id: int, category: dict) -> None:
    if not repository.update(conn, user_id, category_id, category):
        raise NotFoundError(NOT_FOUND)


def delete_category(conn: sqlite3.Connection, user_id: int, category_id: int) -> None:
    if not repository.delete(conn, user_id, category_id):
        raise NotFoundError(NOT_FOUND)
