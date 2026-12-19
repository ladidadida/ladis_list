"""Unit tests for pure pantry helpers."""

from __future__ import annotations

from datetime import date

import pytest

from ha_pantry.services.parsing import (
    ImportedRow,
    format_amount,
    parse_csv,
    parse_date,
    parse_number,
    parse_quantity,
    parse_text,
    shopping_list_url,
)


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


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2027-03-31", date(2027, 3, 31)),
        ("31.03.2027", date(2027, 3, 31)),
        ("1.4.27", date(2027, 4, 1)),
        ("02/2028", date(2028, 2, 29)),
        ("03.2027", date(2027, 3, 31)),
        ("31.02.2027", None),
        ("bald", None),
        (None, None),
    ],
)
def test_parse_date(raw: str | None, expected: date | None) -> None:
    assert parse_date(raw) == expected


def test_parse_number() -> None:
    assert parse_number("1,5") == 1.5
    assert parse_number("-1") is None
    assert parse_number("x") is None
    assert parse_number(None) is None


def test_parse_text_with_area_headers_and_dates() -> None:
    content = (
        "- 2x Erbsen\n"
        "Gefrierschrank:\n"
        "500 g Hackfleisch MHD 31.03.2027\n"
        "\n"
        "Vorrat:\n"
        "• Reis 2027-06-30\n"
        "3 Dosen Tomaten\n"
    )
    assert parse_text(content) == [
        ImportedRow(name="Erbsen", quantity=2.0),
        ImportedRow(
            name="Hackfleisch",
            quantity=500.0,
            unit="g",
            area="Gefrierschrank",
            best_before=date(2027, 3, 31),
        ),
        ImportedRow(name="Reis", area="Vorrat", best_before=date(2027, 6, 30)),
        ImportedRow(name="Tomaten", quantity=3.0, unit="Dosen", area="Vorrat"),
    ]


def test_parse_csv_all_columns() -> None:
    content = (
        "Artikel;Menge;Einheit;Bereich;MHD;Eingefroren;Mindestbestand;Notiz\n"
        "Bolognese;4;Portionen;Truhe;31.12.2027;01.12.2026;2;vom Sonntag\n"
        "Reis;;;;;;;\n"
    )
    assert parse_csv(content) == [
        ImportedRow(
            name="Bolognese",
            quantity=4.0,
            unit="Portionen",
            area="Truhe",
            best_before=date(2027, 12, 31),
            frozen_on=date(2026, 12, 1),
            min_quantity=2.0,
            note="vom Sonntag",
        ),
        ImportedRow(name="Reis"),
    ]


def test_parse_csv_without_header() -> None:
    assert parse_csv("Erbsen,2\n500 g Mehl\n") == [
        ImportedRow(name="Erbsen", quantity=2.0),
        ImportedRow(name="Mehl", quantity=500.0, unit="g"),
    ]


def test_parse_csv_empty() -> None:
    assert parse_csv("") == []
