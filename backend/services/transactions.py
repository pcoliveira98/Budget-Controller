import sqlite3
from typing import Optional

from ..errors import NotFoundError
from ..repositories import transactions as repository


def search_transactions(conn: sqlite3.Connection, month: Optional[str] = None, account_id: Optional[int] = None,
                        category_id: Optional[int] = None, text: Optional[str] = None) -> list[dict]:
    return repository.search(conn, month, account_id, category_id, text)


def create_transaction(conn: sqlite3.Connection, transaction: dict) -> int:
    return repository.create(conn, transaction)


def update_transaction(conn: sqlite3.Connection, transaction_id: int, transaction: dict) -> None:
    if not repository.update(conn, transaction_id, transaction):
        raise NotFoundError("Lançamento não encontrado")


def delete_transaction(conn: sqlite3.Connection, transaction_id: int) -> None:
    repository.delete(conn, transaction_id)
