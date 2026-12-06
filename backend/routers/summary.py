from fastapi import APIRouter

from ..services import summary as service
from .dependencies import Connection, CurrentUser, Month

router = APIRouter(prefix="/api/summary")


@router.get("")
def monthly_summary(month: Month, conn: Connection, user: CurrentUser):
    return service.monthly_summary(conn, user["id"], month)
