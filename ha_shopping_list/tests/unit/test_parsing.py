"""Unit tests for the pure text/CSV parsing helpers."""

from __future__ import annotations

import pytest

from ha_shopping_list.services.parsing import (
    ParsedRow,
    normalize_key,
    parse_csv,
    parse_text,
    split_quantity,
    split_trailing_tags,
)


def test_normalize_key() -> None:
    assert normalize_key("  Frische   MILCH ") == "frische milch"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Milch (A)", ("Milch", ["A"])),
        ("Brot (A) (C)", ("Brot", ["A", "C"])),
        ("Milch", ("Milch", [])),
        ("Milch (1,5%)", ("Milch (1,5%)", [])),
        ("(A)", ("", ["A"])),
    ],
)
def test_split_trailing_tags(raw: str, expected: tuple[str, list[str]]) -> None:
    assert split_trailing_tags(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2x Milch", ("Milch", "2x")),
        ("2 x Milch", ("Milch", "2x")),
        ("500 g Mehl", ("Mehl", "500 g")),
        ("1,5kg Kartoffeln", ("Kartoffeln", "1,5kg")),
        ("3 Eier", ("Eier", "3")),
        ("Milch", ("Milch", None)),
        ("7up", ("7up", None)),
        ("2 Gläser Gurken", ("Gurken", "2 Gläser")),
        ("1 Glasreiniger", ("Glasreiniger", "1")),
    ],
)
def test_split_quantity(raw: str, expected: tuple[str, str | None]) -> None:
    assert split_quantity(raw) == expected


def test_parse_text_strips_bullets_and_blank_lines() -> None:
    content = "- 2x Milch (A)\n\n* Brot\n• Butter\n[ ] Käse\n1. Eier\n   \n"
    assert parse_text(content) == [
        ParsedRow(name="Milch", quantity="2x", marker_tokens=["A"]),
        ParsedRow(name="Brot"),
        ParsedRow(name="Butter"),
        ParsedRow(name="Käse"),
        ParsedRow(name="Eier"),
    ]


def test_parse_csv_with_header_semicolon() -> None:
    content = "\ufeffArtikel;Menge;Kategorie;Markierung\nMilch;2;Milchprodukte;A\nBrot;;;\n"
    assert parse_csv(content) == [
        ParsedRow(name="Milch", quantity="2", category="Milchprodukte", marker_tokens=["A"]),
        ParsedRow(name="Brot"),
    ]


def test_parse_csv_without_header_uses_positions() -> None:
    content = "Milch,2\nBrot\n"
    assert parse_csv(content) == [
        ParsedRow(name="Milch", quantity="2"),
        ParsedRow(name="Brot"),
    ]


def test_parse_csv_quoted_and_quantity_in_name() -> None:
    content = 'name,tags\n"Kaffee, gemahlen",A C\n500 g Mehl,\n'
    assert parse_csv(content) == [
        ParsedRow(name="Kaffee, gemahlen", marker_tokens=["A", "C"]),
        ParsedRow(name="Mehl", quantity="500 g"),
    ]


def test_parse_csv_empty() -> None:
    assert parse_csv("") == []
