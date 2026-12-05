from fastapi import APIRouter

from ..schemas import CategoryIn
from ..services import categories as service
from .dependencies import OK, Connection

router = APIRouter(prefix="/api/categories")


@router.get("")
def list_categories(conn: Connection):
    return service.list_categories(conn)


@router.post("", status_code=201)
def create_category(category: CategoryIn, conn: Connection):
    return {"id": service.create_category(conn, category.model_dump())}


@router.put("/{category_id}")
def update_category(category_id: int, category: CategoryIn, conn: Connection):
    service.update_category(conn, category_id, category.model_dump())
    return OK


@router.delete("/{category_id}")
def delete_category(category_id: int, conn: Connection):
    service.delete_category(conn, category_id)
    return OK
