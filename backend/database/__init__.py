from contextlib import closing

from . import connection
from .ownership import claim_unowned, first_user_id
from .schema import apply_schema


def init() -> None:
    with closing(connection.connect()) as conn, conn:
        apply_schema(conn)
        if owner := first_user_id(conn):
            claim_unowned(conn, owner)
