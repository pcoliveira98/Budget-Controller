from calendar import monthrange
from datetime import date, timedelta
from itertools import count
from typing import Optional

MONTHS_APART = {"monthly": 1, "yearly": 12}


def nth(frequency: str, start: date, n: int) -> date:
    """The n-th occurrence. Monthly and yearly ones keep the start day, or the month's last day when it is shorter."""
    if frequency == "weekly":
        return start + timedelta(weeks=n)
    months = start.month - 1 + n * MONTHS_APART[frequency]
    year, month = start.year + months // 12, months % 12 + 1
    return date(year, month, min(start.day, monthrange(year, month)[1]))


def month_range(month: str) -> tuple[date, date]:
    first = date.fromisoformat(f"{month}-01")
    return first, first.replace(day=monthrange(first.year, first.month)[1])


def dates_between(frequency: str, start: date, after: Optional[date], until: date) -> list[date]:
    """Occurrences later than `after` (when given) and not later than `until`."""
    dates = []
    for n in count():
        day = nth(frequency, start, n)
        if day > until:
            return dates
        if after is None or day > after:
            dates.append(day)


def next_after(frequency: str, start: date, after: Optional[date], end: Optional[date]) -> Optional[date]:
    for n in count():
        day = nth(frequency, start, n)
        if after is None or day > after:
            return day if end is None or day <= end else None
