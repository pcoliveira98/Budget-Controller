from fastapi import APIRouter

from ..schemas import AccountIn
from ..services import accounts as service
from .dependencies import OK, Connection, CurrentUser

router = APIRouter(prefix="/api/accounts")


@router.get("")
def list_accounts(conn: Connection, user: CurrentUser):
    return service.list_accounts(conn, user["id"])


@router.post("", status_code=201)
def create_account(account: AccountIn, conn: Connection, user: CurrentUser):
    return {"id": service.create_account(conn, user["id"], account.model_dump())}


@router.put("/{account_id}")
def update_account(account_id: int, account: AccountIn, conn: Connection, user: CurrentUser):
    service.update_account(conn, user["id"], account_id, account.model_dump())
    return OK


@router.delete("/{account_id}")
def delete_account(account_id: int, conn: Connection, user: CurrentUser):
    service.delete_account(conn, user["id"], account_id)
    return OK
