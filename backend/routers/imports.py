from fastapi import APIRouter

from ..schemas import ImportCommitIn, ImportPreviewIn
from ..services import imports as service
from .dependencies import Connection

router = APIRouter(prefix="/api/import")


@router.get("/profile/{account_id}")
def get_profile(account_id: int, conn: Connection):
    return {"mapping": service.get_profile(conn, account_id)}


@router.post("/preview")
def preview_import(request: ImportPreviewIn, conn: Connection):
    return service.preview_import(conn, request.account_id, request.filename, request.content, request.mapping)


@router.post("/commit")
def commit_import(request: ImportCommitIn, conn: Connection):
    entries = [entry.model_dump(mode="json") for entry in request.entries]
    return service.commit_import(conn, request.account_id, entries, request.mapping)
