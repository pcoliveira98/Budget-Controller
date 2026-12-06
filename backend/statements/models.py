import hashlib
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from ..text import normalize

MAX_DESCRIPTION = 500


@dataclass
class StatementEntry:
    date: date
    signed_amount: int
    description: str
    external_id: Optional[str] = None

    def __post_init__(self):
        self.description = " ".join(self.description.split())[:MAX_DESCRIPTION]

    @property
    def amount(self) -> int:
        return abs(self.signed_amount)

    @property
    def type(self) -> str:
        return "income" if self.signed_amount > 0 else "expense"

    def to_dict(self) -> dict:
        return {"date": self.date.isoformat(), "amount": self.amount, "type": self.type,
                "description": self.description, "external_id": self.external_id}


@dataclass
class ParsedStatement:
    format: str
    entries: list[StatementEntry]
    columns: list[str] = field(default_factory=list)
    mapping: Optional[dict] = None
    skipped: int = 0


def assign_external_ids(entries: list[StatementEntry]) -> list[StatementEntry]:
    """Entries without a bank id get a hash that stays stable across imports of the same file."""
    occurrences: dict[str, int] = {}
    for entry in entries:
        if entry.external_id:
            continue
        key = f"{entry.date.isoformat()}|{entry.signed_amount}|{normalize(entry.description)}"
        occurrences[key] = occurrences.get(key, 0) + 1
        entry.external_id = "h:" + hashlib.sha1(f"{key}|{occurrences[key]}".encode()).hexdigest()[:20]
    return entries
