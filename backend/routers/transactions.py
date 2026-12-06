from typing import Optional

from fastapi import APIRouter

from ..schemas import TransactionIn
from ..services import transactions as service
from .dependencies import OK, Connection, CurrentUser, Month

router = APIRouter(prefix="/api/transactions")


@router.get("")
def search_transactions(conn: Connection, user: CurrentUser,
                        month: Month = None,
                        account_id: Optional[int] = None, category_id: Optional[int] = None,
                        search: Optional[str] = None):
    return service.search_transactions(conn, user["id"], month, account_id, category_id, search)


@router.post("", status_code=201)
def create_transaction(transaction: TransactionIn, conn: Connection, user: CurrentUser):
    return {"id": service.create_transaction(conn, user["id"], transaction.model_dump(mode="json"))}


@router.put("/{transaction_id}")
def update_transaction(transaction_id: int, transaction: TransactionIn, conn: Connection, user: CurrentUser):
    service.update_transaction(conn, user["id"], transaction_id, transaction.model_dump(mode="json"))
    return OK


@router.delete("/{transaction_id}")
def delete_transaction(transaction_id: int, conn: Connection, user: CurrentUser):
    service.delete_transaction(conn, user["id"], transaction_id)
    return OK
