from fastapi import APIRouter

from ..schemas import RuleIn
from ..services import rules as service
from .dependencies import OK, Connection

router = APIRouter(prefix="/api/rules")


@router.get("")
def list_rules(conn: Connection):
    return service.list_rules(conn)


@router.post("", status_code=201)
def create_rule(rule: RuleIn, conn: Connection):
    return {"id": service.create_rule(conn, rule.model_dump())}


@router.post("/apply")
def apply_rules(conn: Connection):
    return {"updated": service.categorize_uncategorized(conn)}


@router.put("/{rule_id}")
def update_rule(rule_id: int, rule: RuleIn, conn: Connection):
    service.update_rule(conn, rule_id, rule.model_dump())
    return OK


@router.delete("/{rule_id}")
def delete_rule(rule_id: int, conn: Connection):
    service.delete_rule(conn, rule_id)
    return OK
