"""Unit tests for pure pantry helpers."""

from __future__ import annotations

import pytest

from ha_pantry.services.parsing import format_amount, parse_quantity, shopping_list_url


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, (1.0, None)),
        ("", (1.0, None)),
        ("2x", (2.0, None)),
        ("2 Stück", (2.0, None)),
        ("3", (3.0, None)),
        ("500 g", (500.0, "g")),
        ("1,5kg", (1.5, "kg")),
        ("2 Dosen", (2.0, "Dosen")),
        ("etwas", (1.0, None)),
    ],
)
def test_parse_quantity(raw: str | None, expected: tuple[float, str | None]) -> None:
    assert parse_quantity(raw) == expected


def test_format_amount() -> None:
    assert format_amount(2.0) == "2"
    assert format_amount(1.5) == "1,5"


def test_shopping_list_url_explicit_setting_wins() -> None:
    assert shopping_list_url(" http://x:1/ ", "abc123-ha-pantry") == "http://x:1"


def test_shopping_list_url_derived_from_sibling_hostname() -> None:
    assert shopping_list_url("", "a1b2c3d4-ha-pantry") == "http://a1b2c3d4-ha-shopping-list:8099"


def test_shopping_list_url_local_fallback() -> None:
    assert shopping_list_url("", "my-laptop") == "http://127.0.0.1:8099"
