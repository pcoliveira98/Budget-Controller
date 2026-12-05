import sqlite3
from typing import Optional

from ..errors import NotFoundError
from ..repositories import transactions as repository
from .references import check_references

NOT_FOUND = "Lançamento não encontrado"


def search_transactions(conn: sqlite3.Connection, user_id: int, month: Optional[str] = None,
                        account_id: Optional[int] = None, category_id: Optional[int] = None,
                        text: Optional[str] = None) -> list[dict]:
    return repository.search(conn, user_id, month, account_id, category_id, text)


def create_transaction(conn: sqlite3.Connection, user_id: int, transaction: dict) -> int:
    check_references(conn, user_id, transaction["account_id"], [transaction["category_id"]])
    return repository.create(conn, user_id, transaction)


def update_transaction(conn: sqlite3.Connection, user_id: int, transaction_id: int, transaction: dict) -> None:
    check_references(conn, user_id, transaction["account_id"], [transaction["category_id"]])
    if not repository.update(conn, user_id, transaction_id, transaction):
        raise NotFoundError(NOT_FOUND)


def delete_transaction(conn: sqlite3.Connection, user_id: int, transaction_id: int) -> None:
    if not repository.delete(conn, user_id, transaction_id):
        raise NotFoundError(NOT_FOUND)
