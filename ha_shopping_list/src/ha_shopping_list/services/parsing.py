"""Pure text parsing helpers for item names, quantities and import files."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

_TRAILING_TAG = re.compile(r"\s*\(([A-Za-zÄÖÜäöü]{1,3})\)\s*$")
_BULLET = re.compile(r"^\s*(?:[-*•·–]|\[[ xX]?\]|\d+[.)](?=\s))\s*")
_UNITS = (
    r"x|×|stk\.?|stück|g|gr|kg|ml|l|ltr\.?|pck\.?|pkg\.?|packung(?:en)?|pack|"
    r"dose(?:n)?|flasche(?:n)?|glas|gläser|becher|bund|beutel|netz|tüte(?:n)?|kiste(?:n)?"
)
_LEADING_QTY = re.compile(
    rf"^(?P<qty>\d+(?:[.,]\d+)?(?:\s*(?:{_UNITS})(?![\wäöüß]))?)\s+(?P<name>\S.*)$",
    re.IGNORECASE,
)

NAME_HEADERS = {"name", "artikel", "produkt", "item", "bezeichnung", "was"}
QUANTITY_HEADERS = {"menge", "anzahl", "quantity", "qty", "stück"}
CATEGORY_HEADERS = {"kategorie", "category", "abteilung", "gruppe"}
MARKER_HEADERS = {"markierung", "markierungen", "marker", "markers", "tags", "tag"}


@dataclass
class ParsedRow:
    name: str
    quantity: str | None = None
    category: str | None = None
    marker_tokens: list[str] = field(default_factory=list)


def normalize_key(name: str) -> str:
    return " ".join(name.split()).casefold()


def split_trailing_tags(name: str) -> tuple[str, list[str]]:
    """Split "Milch (A) (C)" into ("Milch", ["A", "C"])."""
    tags: list[str] = []
    rest = name
    while match := _TRAILING_TAG.search(rest):
        tags.insert(0, match.group(1))
        rest = rest[: match.start()]
    return rest.strip(), tags


def split_quantity(text: str) -> tuple[str, str | None]:
    """Split a leading quantity like "2x Milch" or "500 g Mehl" off a name."""
    match = _LEADING_QTY.match(text.strip())
    if match is None:
        return text.strip(), None
    qty = " ".join(match.group("qty").split())
    if qty.lower().endswith(("x", "×")):
        qty = qty[:-1].strip() + "x"
    return match.group("name").strip(), qty


def parse_text(content: str) -> list[ParsedRow]:
    rows: list[ParsedRow] = []
    for raw in content.splitlines():
        line = _BULLET.sub("", raw).strip()
        if not line:
            continue
        line, tags = split_trailing_tags(line)
        name, qty = split_quantity(line)
        if name:
            rows.append(ParsedRow(name=name, quantity=qty, marker_tokens=tags))
    return rows


def _sniff_dialect(content: str) -> type[csv.Dialect] | csv.Dialect:
    sample = content[:4096]
    try:
        return csv.Sniffer().sniff(sample, delimiters=";,\t")
    except csv.Error:
        return csv.excel


def _column_index(header: list[str], names: set[str]) -> int | None:
    for idx, col in enumerate(header):
        if col.strip().casefold() in names:
            return idx
    return None


def _cell(row: list[str], idx: int | None) -> str | None:
    if idx is None or idx >= len(row):
        return None
    value = row[idx].strip()
    return value or None


def parse_csv(content: str) -> list[ParsedRow]:
    """Parse CSV; columns are detected by header names, else name/quantity by position."""
    content = content.lstrip("\ufeff")
    table = [r for r in csv.reader(io.StringIO(content), _sniff_dialect(content)) if any(r)]
    if not table:
        return []

    header = table[0]
    name_idx = _column_index(header, NAME_HEADERS)
    if name_idx is not None:
        qty_idx = _column_index(header, QUANTITY_HEADERS)
        cat_idx = _column_index(header, CATEGORY_HEADERS)
        marker_idx = _column_index(header, MARKER_HEADERS)
        body = table[1:]
    else:
        name_idx, qty_idx, cat_idx, marker_idx = 0, 1, None, None
        body = table

    rows: list[ParsedRow] = []
    for row in body:
        raw_name = _cell(row, name_idx)
        if raw_name is None:
            continue
        name, tags = split_trailing_tags(raw_name)
        qty = _cell(row, qty_idx)
        if qty is None:
            name, qty = split_quantity(name)
        markers = _cell(row, marker_idx)
        if markers:
            tags += [t for t in re.split(r"[,;|/\s]+", markers) if t]
        if name:
            rows.append(
                ParsedRow(name=name, quantity=qty, category=_cell(row, cat_idx), marker_tokens=tags)
            )
    return rows
