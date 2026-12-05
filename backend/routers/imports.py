from fastapi import APIRouter

from ..schemas import ImportCommitIn, ImportPreviewIn
from ..services import imports as service
from .dependencies import Connection, CurrentUser

router = APIRouter(prefix="/api/import")


@router.get("/profile/{account_id}")
def get_profile(account_id: int, conn: Connection, user: CurrentUser):
    return {"mapping": service.get_profile(conn, user["id"], account_id)}


@router.post("/preview")
def preview_import(request: ImportPreviewIn, conn: Connection, user: CurrentUser):
    return service.preview_import(conn, user["id"], request.account_id, request.filename, request.content,
                                  request.mapping)


@router.post("/commit")
def commit_import(request: ImportCommitIn, conn: Connection, user: CurrentUser):
    entries = [entry.model_dump(mode="json") for entry in request.entries]
    return service.commit_import(conn, user["id"], request.account_id, entries, request.mapping)
