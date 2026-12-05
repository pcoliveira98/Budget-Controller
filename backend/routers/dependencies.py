import sqlite3
from typing import Annotated

from fastapi import Depends

from ..database.connection import transaction

Connection = Annotated[sqlite3.Connection, Depends(transaction)]

OK = {"ok": True}
