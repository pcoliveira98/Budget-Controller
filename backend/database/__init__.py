from contextlib import closing

from . import connection
from .schema import apply_schema
from .seed import seed_defaults


def init() -> None:
    with closing(connection.connect()) as conn, conn:
        apply_schema(conn)
        seed_defaults(conn)
