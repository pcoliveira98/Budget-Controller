import sqlite3
from typing import Iterable, Optional

from ..errors import InvalidReferenceError, NotFoundError
from ..repositories import accounts, categories

INVALID_REFERENCE = "Referência inválida: a conta ou categoria não existe."


def require_account(conn: sqlite3.Connection, user_id: int, account_id: int) -> None:
    if not accounts.exists(conn, user_id, account_id):
        raise NotFoundError("Conta não encontrada")


def check_references(conn: sqlite3.Connection, user_id: int, account_id: Optional[int] = None,
                     category_ids: Iterable[Optional[int]] = ()) -> None:
    """Rejects ids that do not exist or belong to another user, so data never points across users."""
    wanted = {category_id for category_id in category_ids if category_id is not None}
    if account_id is not None and not accounts.exists(conn, user_id, account_id):
        raise InvalidReferenceError(INVALID_REFERENCE)
    if wanted and categories.owned_ids(conn, user_id, wanted) != wanted:
        raise InvalidReferenceError(INVALID_REFERENCE)
