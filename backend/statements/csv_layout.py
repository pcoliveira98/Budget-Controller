import csv
import io

from ..text import normalize

HEADER_HINTS = {
    "date_column": ["data", "date", "time", "dt"],
    "description_column": ["descri", "histor", "lancamento", "memo", "estabelecimento", "title", "operation", "detalhe"],
    "amount_column": ["valor", "amount", "value", "quantia", "change", "montante"],
    "debit_column": ["debito", "saida", "debit"],
    "credit_column": ["credito", "entrada", "credit"],
}


def read_rows(text: str) -> list[list[str]]:
    sample = text[:5000]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=";,\t|").delimiter
    except csv.Error:
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
    return [row for row in csv.reader(io.StringIO(text), delimiter=delimiter) if any(cell.strip() for cell in row)]


def find_header_row(rows: list[list[str]]) -> int:
    """Banks often add account info above the header; the header is the first row naming a date column."""
    for index, row in enumerate(rows[:30]):
        cells = [normalize(cell) for cell in row if cell.strip()]
        if len(cells) >= 2 and any(hint in cell for cell in cells for hint in HEADER_HINTS["date_column"]):
            return index
    return 0


def guess_columns(columns: list[str]) -> dict:
    guessed: dict[str, int] = {}
    names = [normalize(column) for column in columns]
    for field, hints in HEADER_HINTS.items():
        index = next((i for i, name in enumerate(names)
                      if i not in guessed.values() and any(hint in name for hint in hints)), None)
        if index is not None:
            guessed[field] = index
    if "amount_column" in guessed:
        guessed.pop("debit_column", None)
        guessed.pop("credit_column", None)
    return guessed
