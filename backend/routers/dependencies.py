import sqlite3
from typing import Annotated

from fastapi import Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..database.connection import transaction
from ..services import auth

Connection = Annotated[sqlite3.Connection, Depends(transaction)]
Bearer = Annotated[HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))]
Month = Annotated[str, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]

OK = {"ok": True}


def current_user(conn: Connection, credentials: Bearer) -> dict:
    return auth.authenticate(conn, credentials.credentials if credentials else None)


CurrentUser = Annotated[dict, Depends(current_user)]


def client_address(request: Request) -> str:
    """The caller's IP. Behind a proxy it comes from X-Forwarded-For when uvicorn trusts that proxy."""
    return request.client.host if request.client else "unknown"


ClientAddress = Annotated[str, Depends(client_address)]
