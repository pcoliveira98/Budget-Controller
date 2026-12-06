from dataclasses import asdict, dataclass, fields
from typing import Optional

from ..errors import InvalidInputError
from .amounts import parse_amount
from .csv_layout import find_header_row, guess_columns, read_rows
from .dates import parse_date
from .models import ParsedStatement, StatementEntry, assign_external_ids


@dataclass
class CsvMapping:
    header_row: int = 0
    date_column: Optional[int] = None
    description_column: Optional[int] = None
    amount_column: Optional[int] = None
    debit_column: Optional[int] = None
    credit_column: Optional[int] = None
    date_format: str = "auto"
    invert: bool = False

    @classmethod
    def from_dict(cls, data: dict) -> "CsvMapping":
        known = {f.name for f in fields(cls)}
        return cls(**{key: value for key, value in data.items() if key in known})

    def to_dict(self) -> dict:
        return {key: value for key, value in asdict(self).items() if value is not None}


def cell(row: list[str], index: Optional[int]) -> str:
    return row[index] if index is not None and index < len(row) else ""


def row_amount(row: list[str], mapping: CsvMapping) -> Optional[int]:
    if mapping.amount_column is not None:
        return parse_amount(cell(row, mapping.amount_column))
    credit = parse_amount(cell(row, mapping.credit_column)) or 0
    debit = parse_amount(cell(row, mapping.debit_column)) or 0
    return abs(credit) - abs(debit)


def row_to_entry(row: list[str], mapping: CsvMapping) -> Optional[StatementEntry]:
    day = parse_date(cell(row, mapping.date_column), mapping.date_format)
    amount = row_amount(row, mapping)
    if day is None or not amount:
        return None
    return StatementEntry(day, -amount if mapping.invert else amount, cell(row, mapping.description_column))


def resolve_mapping(rows: list[list[str]], saved: dict) -> tuple[CsvMapping, list[str]]:
    header_row = saved.get("header_row", find_header_row(rows))
    columns = [column.strip() for column in rows[header_row]]
    has_saved_columns = any(key.endswith("_column") for key in saved)
    guessed = {} if has_saved_columns else guess_columns(columns)
    return CsvMapping.from_dict({"header_row": header_row, **guessed, **saved}), columns


def parse_csv(text: str, saved: Optional[dict] = None) -> ParsedStatement:
    rows = read_rows(text)
    if not rows:
        raise InvalidInputError("Arquivo CSV vazio.")
    mapping, columns = resolve_mapping(rows, saved or {})
    entries = [row_to_entry(row, mapping) for row in rows[mapping.header_row + 1:]]
    valid = [entry for entry in entries if entry]
    return ParsedStatement("csv", assign_external_ids(valid), columns, mapping.to_dict(), len(entries) - len(valid))
