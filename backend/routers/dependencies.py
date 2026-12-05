import sqlite3
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..database.connection import transaction
from ..services import auth

Connection = Annotated[sqlite3.Connection, Depends(transaction)]
Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]

OK = {"ok": True}


def current_user(conn: Connection, credentials: Bearer) -> dict:
    return auth.authenticate(conn, credentials.credentials if credentials else None)


CurrentUser = Annotated[dict, Depends(current_user)]
