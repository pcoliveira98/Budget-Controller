from typing import Optional

from .csv_parser import parse_csv
from .encoding import decode
from .models import ParsedStatement, StatementEntry
from .ofx_parser import is_ofx, parse_ofx

__all__ = ["ParsedStatement", "StatementEntry", "parse_statement"]


def parse_statement(filename: str, raw: bytes, mapping: Optional[dict] = None) -> ParsedStatement:
    text = decode(raw)
    if is_ofx(filename, text):
        return ParsedStatement("ofx", parse_ofx(text))
    return parse_csv(text, mapping)
