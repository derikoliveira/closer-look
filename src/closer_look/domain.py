"""Invoice fields and the rules for normalizing them. No I/O."""

import re
import unicodedata
from datetime import datetime

FIELDS = ("supplier", "tax_id", "number", "date", "total")

# CEAP gives ISO timestamps, the model may answer in the Brazilian format.
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y")


def normalize(field: str, value: object) -> str | None:
    assert field in FIELDS, field
    if value is None:
        return None
    text = str(value).strip()
    if text == "":
        return None
    match field:
        case "tax_id":
            return re.sub(r"\D", "", text) or None
        case "number":
            return re.sub(r"\D", "", text).lstrip("0") or None
        case "date":
            return normalize_date(text)
        case "total":
            return normalize_total(text)
        case "supplier":
            return normalize_supplier(text)


def normalize_date(text: str) -> str:
    """ISO date, or the text unchanged when no known format parses it."""
    assert text != ""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text[:10], date_format).date().isoformat()
        except ValueError:
            pass
    return text


def normalize_total(text: str) -> str:
    """Two decimal places, or the text unchanged when it is not a number."""
    assert text != ""
    try:
        return f"{float(text):.2f}"
    except ValueError:
        return text


def normalize_supplier(text: str) -> str | None:
    """Lowercase ASCII words without punctuation; None when nothing is left."""
    assert text != ""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^\w\s]", " ", ascii_text).casefold().split()) or None
