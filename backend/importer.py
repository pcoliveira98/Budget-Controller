import csv
import hashlib
import io
import re
import unicodedata
from datetime import date, datetime
from typing import Optional

DATE_FORMATS = ["%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y"]

HEADER_HINTS = {
    "date_column": ["data", "date", "time", "dt"],
    "description_column": ["descri", "histor", "lancamento", "memo", "estabelecimento", "title", "operation", "detalhe"],
    "amount_column": ["valor", "amount", "value", "quantia", "change", "montante"],
    "debit_column": ["debito", "saida", "debit"],
    "credit_column": ["credito", "entrada", "credit"],
}


class ParseError(ValueError):
    pass


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text if not unicodedata.combining(c)).lower().strip()


def decode(raw: bytes) -> str:
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def parse_amount(value: str) -> Optional[int]:
    s = (value or "").replace("R$", "").replace("\xa0", "").replace(" ", "").strip()
    if not s:
        return None
    negative = s.startswith("-") or s.endswith("-") or (s.startswith("(") and s.endswith(")"))
    s = s.strip("-+()")
    if "," in s and "." in s:
        decimal = "," if s.rfind(",") > s.rfind(".") else "."
    elif "," in s:
        decimal = "," if s.count(",") == 1 else None
    elif "." in s:
        integer, fraction = s.split(".", 1)
        is_thousands = s.count(".") > 1 or (len(fraction) == 3 and integer.strip("0") != "")
        decimal = None if is_thousands else "."
    else:
        decimal = None
    thousands = {",", "."} - {decimal}
    for sep in thousands:
        s = s.replace(sep, "")
    if decimal:
        s = s.replace(decimal, ".")
    try:
        cents = round(float(s) * 100)
    except ValueError:
        return None
    return -cents if negative else cents


def parse_date(value: str, fmt: str = "auto") -> Optional[date]:
    s = (value or "").strip().split(" ")[0].split("T")[0]
    if not s:
        return None
    if re.fullmatch(r"\d{8}", s):
        s = f"{s[:4]}-{s[4:6]}-{s[6:]}"
    formats = DATE_FORMATS if fmt == "auto" else [fmt]
    for f in formats:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None


def with_external_ids(items: list[dict]) -> list[dict]:
    seen: dict[str, int] = {}
    for item in items:
        if item.get("external_id"):
            continue
        key = f"{item['date']}|{item['signed_amount']}|{normalize(item['description'])}"
        seen[key] = seen.get(key, 0) + 1
        item["external_id"] = "h:" + hashlib.sha1(f"{key}|{seen[key]}".encode()).hexdigest()[:20]
    return items


def to_entry(day: date, signed_amount: int, description: str, external_id: Optional[str] = None) -> dict:
    return {
        "date": day.isoformat(),
        "signed_amount": signed_amount,
        "amount": abs(signed_amount),
        "type": "income" if signed_amount > 0 else "expense",
        "description": " ".join(description.split()),
        "external_id": external_id,
    }


def ofx_tag(block: str, tag: str) -> str:
    match = re.search(rf"<{tag}>([^<\r\n]*)", block, re.I)
    return match.group(1).strip() if match else ""


def parse_ofx(text: str) -> list[dict]:
    blocks = re.findall(r"<STMTTRN>(.*?)(?=</STMTTRN>|<STMTTRN>|</BANKTRANLIST>)", text, re.S | re.I)
    if not blocks:
        raise ParseError("Nenhum lançamento encontrado no arquivo OFX.")
    entries = []
    for block in blocks:
        day = parse_date(ofx_tag(block, "DTPOSTED")[:8])
        amount = parse_amount(ofx_tag(block, "TRNAMT"))
        if day is None or not amount:
            continue
        description = ofx_tag(block, "MEMO") or ofx_tag(block, "NAME")
        fitid = ofx_tag(block, "FITID")
        entries.append(to_entry(day, amount, description, f"ofx:{fitid}" if fitid else None))
    return with_external_ids(entries)


def read_csv_rows(text: str) -> list[list[str]]:
    sample = text[:5000]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=";,\t|").delimiter
    except csv.Error:
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
    return [row for row in csv.reader(io.StringIO(text), delimiter=delimiter) if any(c.strip() for c in row)]


def find_header_row(rows: list[list[str]]) -> int:
    for i, row in enumerate(rows[:30]):
        cells = [normalize(c) for c in row if c.strip()]
        if len(cells) >= 2 and any(any(h in c for h in HEADER_HINTS["date_column"]) for c in cells):
            return i
    return 0


def guess_mapping(columns: list[str]) -> dict:
    mapping = {}
    normalized = [normalize(c) for c in columns]
    for field, hints in HEADER_HINTS.items():
        for i, name in enumerate(normalized):
            if i in mapping.values():
                continue
            if any(h in name for h in hints):
                mapping[field] = i
                break
    if "amount_column" in mapping:
        mapping.pop("debit_column", None)
        mapping.pop("credit_column", None)
    return mapping


def parse_csv(text: str, mapping: Optional[dict]) -> tuple[list[dict], list[str], dict, int]:
    rows = read_csv_rows(text)
    if not rows:
        raise ParseError("Arquivo CSV vazio.")
    header_row = (mapping or {}).get("header_row", find_header_row(rows))
    columns = [c.strip() for c in rows[header_row]]
    mapping = {"header_row": header_row, "date_format": "auto", "invert": False, **guess_mapping(columns), **(mapping or {})}

    def cell(row, key):
        index = mapping.get(key)
        return row[index] if index is not None and index < len(row) else ""

    entries, skipped = [], 0
    for row in rows[header_row + 1:]:
        day = parse_date(cell(row, "date_column"), mapping["date_format"])
        if mapping.get("amount_column") is not None:
            amount = parse_amount(cell(row, "amount_column"))
        else:
            credit = parse_amount(cell(row, "credit_column")) or 0
            debit = parse_amount(cell(row, "debit_column")) or 0
            amount = abs(credit) - abs(debit)
        if day is None or not amount:
            skipped += 1
            continue
        if mapping["invert"]:
            amount = -amount
        entries.append(to_entry(day, amount, cell(row, "description_column")))
    return with_external_ids(entries), columns, mapping, skipped


def parse_file(filename: str, raw: bytes, mapping: Optional[dict] = None) -> dict:
    text = decode(raw)
    if filename.lower().endswith(".ofx") or "<OFX>" in text[:2000].upper():
        return {"format": "ofx", "entries": parse_ofx(text), "columns": [], "mapping": None, "skipped": 0}
    entries, columns, mapping, skipped = parse_csv(text, mapping)
    return {"format": "csv", "entries": entries, "columns": columns, "mapping": mapping, "skipped": skipped}


def match_rule(description: str, entry_type: str, rules: list[dict]) -> Optional[int]:
    text = normalize(description)
    best = None
    for rule in rules:
        pattern = normalize(rule["pattern"])
        if pattern and pattern in text and rule["category_type"] == entry_type:
            if best is None or len(pattern) > len(normalize(best["pattern"])):
                best = rule
    return best["category_id"] if best else None
