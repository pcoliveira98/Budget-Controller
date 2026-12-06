from fastapi import APIRouter, Response

from ..schemas import PasswordConfirmation
from ..services import user as service
from .auth import COOKIE
from .dependencies import OK, ClientAddress, Connection, CurrentUser

router = APIRouter(prefix="/api/user")


@router.get("/export")
def export_data(conn: Connection, user: CurrentUser):
    return service.export_data(conn, user["id"])


@router.delete("")
def delete_account(body: PasswordConfirmation, response: Response, conn: Connection, user: CurrentUser,
                   address: ClientAddress):
    service.delete_account(conn, user, body.password, address)
    response.delete_cookie(**COOKIE)
    return OK
