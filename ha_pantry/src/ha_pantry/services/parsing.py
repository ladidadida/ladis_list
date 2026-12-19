"""Pure helpers: quantity parsing and Shopping List address resolution."""

from __future__ import annotations

import re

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
