from fastapi import APIRouter

from ..schemas import AccountIn
from ..services import accounts as service
from .dependencies import OK, Connection

router = APIRouter(prefix="/api/accounts")


@router.get("")
def list_accounts(conn: Connection):
    return service.list_accounts(conn)


@router.post("", status_code=201)
def create_account(account: AccountIn, conn: Connection):
    return {"id": service.create_account(conn, account.model_dump())}


@router.put("/{account_id}")
def update_account(account_id: int, account: AccountIn, conn: Connection):
    service.update_account(conn, account_id, account.model_dump())
    return OK


@router.delete("/{account_id}")
def delete_account(account_id: int, conn: Connection):
    service.delete_account(conn, account_id)
    return OK
