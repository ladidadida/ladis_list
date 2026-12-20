"""Unit tests for barcode normalization and Open Food Facts parsing."""

from __future__ import annotations

import pytest

from ha_pantry.services.barcodes import normalize_code
from ha_pantry.services.products import is_product_code, parse_product


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" 4006040 052906 ", "4006040052906"),
        ("4-006040-05290-6", "4006040052906"),
        ("https://example.org/a b", "https://example.org/a b"),
        ("ABC-123", "ABC-123"),
    ],
)
def test_normalize_code(raw: str, expected: str) -> None:
    assert normalize_code(raw) == expected


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("40052906", True),
        ("036000291452", True),
        ("4006040052906", True),
        ("14006040052903", True),
        ("12345", False),
        ("40060400529061", True),
        ("ABC12345", False),
    ],
)
def test_is_product_code(code: str, expected: bool) -> None:
    assert is_product_code(code) is expected


def test_parse_product_prefers_german_name() -> None:
    info = parse_product(
        {
            "status": 1,
            "product": {
                "product_name": "Hazelnut spread",
                "product_name_de": "Nuss-Nougat-Creme",
                "brands": "Acme, Acme Foods",
                "quantity": "400 g",
            },
        }
    )
    assert info is not None
    assert (info.name, info.brand, info.package) == ("Nuss-Nougat-Creme", "Acme", "400 g")


def test_parse_product_falls_back_to_generic_name_then_brand() -> None:
    generic = parse_product(
        {"status": 1, "product": {"product_name": " ", "generic_name": "Milch"}}
    )
    assert generic is not None and generic.name == "Milch"
    brand_only = parse_product({"status": 1, "product": {"brands": "Acme"}})
    assert brand_only is not None and brand_only.name == "Acme"


@pytest.mark.parametrize(
    "data",
    [
        {"status": 0, "status_verbose": "product not found"},
        {"status": 1, "product": {}},
        {"status": 1},
    ],
)
def test_parse_product_without_usable_data(data: dict[str, object]) -> None:
    assert parse_product(data) is None
