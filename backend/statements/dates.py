import re
from datetime import date, datetime
from typing import Optional

DATE_FORMATS = ["%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y"]


def parse_date(value: str, fmt: str = "auto") -> Optional[date]:
    text = (value or "").strip().split(" ")[0].split("T")[0]
    if not text:
        return None
    if re.fullmatch(r"\d{8}", text):
        text = f"{text[:4]}-{text[4:6]}-{text[6:]}"
    for candidate in DATE_FORMATS if fmt == "auto" else [fmt]:
        try:
            return datetime.strptime(text, candidate).date()
        except ValueError:
            continue
    return None
