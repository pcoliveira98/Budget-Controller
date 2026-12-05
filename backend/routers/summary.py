from fastapi import APIRouter

from ..services import summary as service
from .dependencies import Connection

router = APIRouter(prefix="/api/summary")


@router.get("")
def monthly_summary(month: str, conn: Connection):
    return service.monthly_summary(conn, month)
