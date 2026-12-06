from fastapi import APIRouter

from ..schemas import GenerateIn, RecurringIn
from ..services import recurring as service
from .dependencies import OK, Connection, CurrentUser

router = APIRouter(prefix="/api/recurring")


@router.get("")
def list_recurring(conn: Connection, user: CurrentUser):
    return service.list_recurring(conn, user["id"])


@router.post("", status_code=201)
def create_recurring(recurring: RecurringIn, conn: Connection, user: CurrentUser):
    return {"id": service.create_recurring(conn, user["id"], recurring.model_dump(mode="json"))}


@router.post("/generate")
def generate_due(body: GenerateIn, conn: Connection, user: CurrentUser):
    return {"created": service.generate_due(conn, user["id"], body.today)}


@router.put("/{recurring_id}")
def update_recurring(recurring_id: int, recurring: RecurringIn, conn: Connection, user: CurrentUser):
    service.update_recurring(conn, user["id"], recurring_id, recurring.model_dump(mode="json"))
    return OK


@router.delete("/{recurring_id}")
def delete_recurring(recurring_id: int, conn: Connection, user: CurrentUser):
    service.delete_recurring(conn, user["id"], recurring_id)
    return OK
