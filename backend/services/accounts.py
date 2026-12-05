import sqlite3

from ..errors import ConflictError, NotFoundError
from ..repositories import accounts as repository


def list_accounts(conn: sqlite3.Connection) -> list[dict]:
    return repository.list_with_balance(conn)


def create_account(conn: sqlite3.Connection, account: dict) -> int:
    return repository.create(conn, account)


def update_account(conn: sqlite3.Connection, account_id: int, account: dict) -> None:
    if not repository.update(conn, account_id, account):
        raise NotFoundError("Conta não encontrada")


def delete_account(conn: sqlite3.Connection, account_id: int) -> None:
    if repository.has_transactions(conn, account_id):
        raise ConflictError("Conta possui lançamentos. Desative-a em vez de excluir.")
    repository.delete(conn, account_id)
