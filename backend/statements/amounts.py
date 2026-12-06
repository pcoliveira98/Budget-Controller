from typing import Optional


def decimal_separator(number: str) -> Optional[str]:
    if "," in number and "." in number:
        return "," if number.rfind(",") > number.rfind(".") else "."
    if "," in number:
        return "," if number.count(",") == 1 else None
    if "." in number:
        integer, fraction = number.split(".", 1)
        is_thousands = number.count(".") > 1 or (len(fraction) == 3 and integer.strip("0") != "")
        return None if is_thousands else "."
    return None


def parse_amount(value: str) -> Optional[int]:
    """Parses Brazilian or US formatted amounts into signed cents."""
    text = (value or "").replace("R$", "").replace("\xa0", "").replace(" ", "").strip()
    if not text:
        return None
    negative = text.startswith("-") or text.endswith("-") or (text.startswith("(") and text.endswith(")"))
    number = text.strip("-+()")
    decimal = decimal_separator(number)
    for separator in {",", "."} - {decimal}:
        number = number.replace(separator, "")
    if decimal:
        number = number.replace(decimal, ".")
    try:
        cents = round(float(number) * 100)
    except ValueError:
        return None
    return -cents if negative else cents
