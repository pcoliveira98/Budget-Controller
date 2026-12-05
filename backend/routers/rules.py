from fastapi import APIRouter

from ..schemas import RuleIn
from ..services import rules as service
from .dependencies import OK, Connection, CurrentUser

router = APIRouter(prefix="/api/rules")


@router.get("")
def list_rules(conn: Connection, user: CurrentUser):
    return service.list_rules(conn, user["id"])


@router.post("", status_code=201)
def create_rule(rule: RuleIn, conn: Connection, user: CurrentUser):
    return {"id": service.create_rule(conn, user["id"], rule.model_dump())}


@router.post("/apply")
def apply_rules(conn: Connection, user: CurrentUser):
    return {"updated": service.categorize_uncategorized(conn, user["id"])}


@router.put("/{rule_id}")
def update_rule(rule_id: int, rule: RuleIn, conn: Connection, user: CurrentUser):
    service.update_rule(conn, user["id"], rule_id, rule.model_dump())
    return OK


@router.delete("/{rule_id}")
def delete_rule(rule_id: int, conn: Connection, user: CurrentUser):
    service.delete_rule(conn, user["id"], rule_id)
    return OK
