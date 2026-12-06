import sqlite3

from ..errors import ConflictError, NotFoundError
from ..repositories import accounts as repository
from ..repositories import recurring
from .references import require_account


def list_accounts(conn: sqlite3.Connection, user_id: int) -> list[dict]:
    return repository.list_with_balance(conn, user_id)


def create_account(conn: sqlite3.Connection, user_id: int, account: dict) -> int:
    return repository.create(conn, user_id, account)


def update_account(conn: sqlite3.Connection, user_id: int, account_id: int, account: dict) -> None:
    if not repository.update(conn, user_id, account_id, account):
        raise NotFoundError("Conta não encontrada")


def delete_account(conn: sqlite3.Connection, user_id: int, account_id: int) -> None:
    require_account(conn, user_id, account_id)
    if repository.has_transactions(conn, account_id):
        raise ConflictError("Conta possui lançamentos. Desative-a em vez de excluir.")
    if recurring.uses_account(conn, account_id):
        raise ConflictError("Conta possui lançamentos recorrentes. Exclua-os antes.")
    repository.delete(conn, user_id, account_id)
