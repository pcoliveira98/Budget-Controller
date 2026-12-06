from typing import Annotated

from fastapi import APIRouter, Cookie, Response

from ..schemas import Credentials, NewUser
from ..security.tokens import REFRESH_TTL
from ..services import auth as service
from ..settings import COOKIE_SECURE
from .dependencies import OK, ClientAddress, Connection

router = APIRouter(prefix="/api/auth")

COOKIE = {"key": "refresh_token", "path": "/api/auth", "secure": COOKIE_SECURE, "httponly": True, "samesite": "strict"}
RefreshCookie = Annotated[str | None, Cookie()]


def signed_in(response: Response, result: service.SignedIn) -> dict:
    response.set_cookie(value=result.refresh_token, max_age=REFRESH_TTL, **COOKIE)
    return {"access_token": result.access_token, "user": result.user}


@router.post("/register", status_code=201)
def register(body: NewUser, response: Response, conn: Connection, address: ClientAddress):
    return signed_in(response, service.register(conn, body.email, body.password, address))


@router.post("/login")
def login(body: Credentials, response: Response, conn: Connection, address: ClientAddress):
    return signed_in(response, service.login(conn, body.email, body.password, address))


@router.post("/refresh")
def refresh(response: Response, conn: Connection, refresh_token: RefreshCookie = None):
    return signed_in(response, service.refresh(conn, refresh_token))


@router.post("/logout")
def logout(response: Response, conn: Connection, refresh_token: RefreshCookie = None):
    service.logout(conn, refresh_token)
    response.delete_cookie(**COOKIE)
    return OK
