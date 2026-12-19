"""Pure helpers: quantity/date parsing, import files, Shopping List address."""

from __future__ import annotations

import calendar
import csv
import io
import re
from dataclasses import dataclass
from datetime import date

_QTY = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*([^\d\s].*)?$")
_TIMES = {"x", "×", "stk", "stk.", "stück"}

PANTRY_HOST_SUFFIX = "-ha-pantry"
SHOPPING_LIST_HOST_SUFFIX = "-ha-shopping-list"
SHOPPING_LIST_PORT = 8099
LOCAL_SHOPPING_LIST_URL = f"http://127.0.0.1:{SHOPPING_LIST_PORT}"


def parse_quantity(text: str | None) -> tuple[float, str | None]:
    """Turn Shopping List quantities like "2x", "500 g" or "1,5kg" into (amount, unit)."""
    if not text:
        return 1.0, None
    match = _QTY.match(text)
    if match is None:
        return 1.0, None
    amount = float(match.group(1).replace(",", "."))
    unit = (match.group(2) or "").strip()
    if not unit or unit.casefold() in _TIMES:
        return amount, None
    return amount, unit[:30]


def format_amount(amount: float) -> str:
    return f"{amount:g}".replace(".", ",")


def shopping_list_url(configured: str, hostname: str) -> str:
    """Explicit setting wins; otherwise derive the sibling add-on's hostname.

    Add-ons from the same repository share the "<repo-hash>-" hostname prefix.
    """
    if configured.strip():
        return configured.strip().rstrip("/")
    if hostname.endswith(PANTRY_HOST_SUFFIX):
        prefix = hostname[: -len(PANTRY_HOST_SUFFIX)]
        return f"http://{prefix}{SHOPPING_LIST_HOST_SUFFIX}:{SHOPPING_LIST_PORT}"
    return LOCAL_SHOPPING_LIST_URL


# ─── Import parsing ──────────────────────────────────────────────────────────

_BULLET = re.compile(r"^\s*(?:[-*•·–]|\[[ xX]?\]|\d+[.)](?=\s))\s*")
_UNITS = (
    r"x|×|stk\.?|stück|g|gr|kg|ml|l|ltr\.?|pck\.?|pkg\.?|packung(?:en)?|pack|portion(?:en)?|"
    r"dose(?:n)?|flasche(?:n)?|glas|gläser|becher|bund|beutel|netz|tüte(?:n)?|kiste(?:n)?"
)
_LEADING_QTY = re.compile(
    rf"^(?P<qty>\d+(?:[.,]\d+)?(?:\s*(?:{_UNITS})(?![\wäöüß]))?)\s+(?P<name>\S.*)$",
    re.IGNORECASE,
)
_DATE_PATTERNS = (
    re.compile(r"^(?P<y>\d{4})-(?P<m>\d{1,2})-(?P<d>\d{1,2})$"),
    re.compile(r"^(?P<d>\d{1,2})\.(?P<m>\d{1,2})\.(?P<y>\d{2}|\d{4})$"),
    re.compile(r"^(?P<m>\d{1,2})[./](?P<y>\d{4})$"),
)
_TRAILING_DATE = re.compile(
    r"\s+(?:mhd\s*:?\s*)?(\d{4}-\d{1,2}-\d{1,2}|\d{1,2}\.\d{1,2}\.\d{2,4}|\d{1,2}[./]\d{4})\s*$",
    re.IGNORECASE,
)

NAME_HEADERS = {"name", "artikel", "produkt", "item", "bezeichnung", "was"}
QUANTITY_HEADERS = {"menge", "anzahl", "quantity", "qty", "stück"}
UNIT_HEADERS = {"einheit", "unit"}
AREA_HEADERS = {"bereich", "lagerort", "ort", "area", "fach", "lager"}
BEST_BEFORE_HEADERS = {"mhd", "haltbar bis", "haltbarkeit", "ablaufdatum", "best before"}
FROZEN_HEADERS = {"eingefroren", "eingefroren am", "einfrierdatum", "frozen", "frozen on"}
MIN_HEADERS = {"mindestbestand", "min", "minimum", "min quantity"}
NOTE_HEADERS = {"notiz", "note", "bemerkung", "kommentar"}


@dataclass
class ImportedRow:
    name: str
    quantity: float = 1.0
    unit: str | None = None
    area: str | None = None
    best_before: date | None = None
    frozen_on: date | None = None
    min_quantity: float | None = None
    note: str | None = None


def parse_date(text: str | None) -> date | None:
    """Accept 2027-03-31, 31.03.2027, 31.03.27 and 03/2027 (end of that month)."""
    if not text:
        return None
    value = text.strip()
    for pattern in _DATE_PATTERNS:
        match = pattern.match(value)
        if match is None:
            continue
        parts = match.groupdict()
        year = int(parts["y"])
        if year < 100:
            year += 2000
        month = int(parts["m"])
        try:
            if "d" in parts:
                return date(year, month, int(parts["d"]))
            return date(year, month, calendar.monthrange(year, month)[1])
        except ValueError:
            return None
    return None


def parse_number(text: str | None) -> float | None:
    if not text:
        return None
    try:
        value = float(text.strip().replace(",", "."))
    except ValueError:
        return None
    return value if value >= 0 else None


def _split_line(text: str) -> tuple[str, float, str | None]:
    match = _LEADING_QTY.match(text.strip())
    if match is None:
        return text.strip(), 1.0, None
    amount, unit = parse_quantity(match.group("qty"))
    return match.group("name").strip(), amount, unit


def parse_text(content: str) -> list[ImportedRow]:
    """One item per line; a line ending in ":" selects the area for the following lines."""
    rows: list[ImportedRow] = []
    area: str | None = None
    for raw in content.splitlines():
        line = _BULLET.sub("", raw).strip()
        if not line:
            continue
        if line.endswith(":"):
            area = line[:-1].strip() or None
            continue
        best_before = None
        if match := _TRAILING_DATE.search(line):
            best_before = parse_date(match.group(1))
            if best_before is not None:
                line = line[: match.start()].strip()
        name, amount, unit = _split_line(line)
        if name:
            rows.append(
                ImportedRow(
                    name=name[:200], quantity=amount, unit=unit, area=area, best_before=best_before
                )
            )
    return rows


def _sniff_dialect(content: str) -> type[csv.Dialect] | csv.Dialect:
    try:
        return csv.Sniffer().sniff(content[:4096], delimiters=";,\t")
    except csv.Error:
        return csv.excel


def _column(header: list[str], names: set[str]) -> int | None:
    for idx, col in enumerate(header):
        if col.strip().casefold() in names:
            return idx
    return None


def _cell(row: list[str], idx: int | None) -> str | None:
    if idx is None or idx >= len(row):
        return None
    return row[idx].strip() or None


def parse_csv(content: str) -> list[ImportedRow]:
    """Columns are detected by header names, else name/quantity by position."""
    content = content.lstrip("\ufeff")
    table = [r for r in csv.reader(io.StringIO(content), _sniff_dialect(content)) if any(r)]
    if not table:
        return []
    header = table[0]
    name_idx = _column(header, NAME_HEADERS)
    if name_idx is None:
        cols = {"name": 0, "qty": 1}
        body = table
    else:
        cols = {"name": name_idx}
        for key, names in (
            ("qty", QUANTITY_HEADERS),
            ("unit", UNIT_HEADERS),
            ("area", AREA_HEADERS),
            ("best_before", BEST_BEFORE_HEADERS),
            ("frozen_on", FROZEN_HEADERS),
            ("min", MIN_HEADERS),
            ("note", NOTE_HEADERS),
        ):
            if (idx := _column(header, names)) is not None:
                cols[key] = idx
        body = table[1:]

    rows: list[ImportedRow] = []
    for row in body:
        raw_name = _cell(row, cols["name"])
        if raw_name is None:
            continue
        qty_text = _cell(row, cols.get("qty"))
        if qty_text is None:
            name, amount, unit = _split_line(raw_name)
        else:
            name = raw_name
            amount, unit = parse_quantity(qty_text)
        unit = _cell(row, cols.get("unit")) or unit
        rows.append(
            ImportedRow(
                name=name[:200],
                quantity=amount,
                unit=unit[:30] if unit else None,
                area=_cell(row, cols.get("area")),
                best_before=parse_date(_cell(row, cols.get("best_before"))),
                frozen_on=parse_date(_cell(row, cols.get("frozen_on"))),
                min_quantity=parse_number(_cell(row, cols.get("min"))),
                note=(_cell(row, cols.get("note")) or "")[:500] or None,
            )
        )
    return rows
