import re
from typing import Optional

from ..errors import InvalidInputError
from .amounts import parse_amount
from .dates import parse_date
from .models import StatementEntry, assign_external_ids

TRANSACTION_BLOCK = re.compile(r"<STMTTRN>(.*?)(?=</STMTTRN>|<STMTTRN>|</BANKTRANLIST>)", re.S | re.I)


def is_ofx(filename: str, text: str) -> bool:
    return filename.lower().endswith(".ofx") or "<OFX>" in text[:2000].upper()


def tag(block: str, name: str) -> str:
    match = re.search(rf"<{name}>([^<\r\n]*)", block, re.I)
    return match.group(1).strip() if match else ""


def block_to_entry(block: str) -> Optional[StatementEntry]:
    day = parse_date(tag(block, "DTPOSTED")[:8])
    amount = parse_amount(tag(block, "TRNAMT"))
    if day is None or not amount:
        return None
    fitid = tag(block, "FITID")
    return StatementEntry(day, amount, tag(block, "MEMO") or tag(block, "NAME"), f"ofx:{fitid}" if fitid else None)


def parse_ofx(text: str) -> list[StatementEntry]:
    blocks = TRANSACTION_BLOCK.findall(text)
    if not blocks:
        raise InvalidInputError("Nenhum lançamento encontrado no arquivo OFX.")
    return assign_external_ids([entry for entry in map(block_to_entry, blocks) if entry])
