"""Product lookup by barcode in Open Food Facts."""

from __future__ import annotations

import logging
from collections.abc import Generator
from typing import Any

import httpx

from .._version import __version__
from ..models.barcode import ProductInfo
from ..settings import get_settings

logger = logging.getLogger(__name__)

OPEN_FOOD_FACTS_URL = "https://world.openfoodfacts.org"
TIMEOUT = 5.0
USER_AGENT = f"ha-pantry/{__version__} (Home Assistant add-on)"
_FIELDS = "product_name,product_name_de,generic_name_de,generic_name,brands,quantity"


def is_product_code(code: str) -> bool:
    """EAN-8, UPC-A, EAN-13 and GTIN-14 are the codes Open Food Facts knows."""
    return code.isdigit() and len(code) in (8, 12, 13, 14)


def _text(product: dict[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = product.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def parse_product(data: dict[str, Any]) -> ProductInfo | None:
    product = data.get("product")
    if data.get("status") != 1 or not isinstance(product, dict):
        return None
    fields: dict[str, Any] = product
    brands = _text(fields, "brands")
    brand = brands.split(",")[0].strip() if brands else None
    name = _text(fields, "product_name_de", "product_name", "generic_name_de", "generic_name")
    if name is None:
        name = brand
    if name is None:
        return None
    return ProductInfo(name=name, brand=brand, package=_text(fields, "quantity"))


class ProductLookup:
    def __init__(
        self, base_url: str = OPEN_FOOD_FACTS_URL, transport: httpx.BaseTransport | None = None
    ):
        self._http = httpx.Client(
            base_url=base_url,
            headers={"User-Agent": USER_AGENT},
            timeout=TIMEOUT,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    def find(self, code: str) -> ProductInfo | None:
        if not is_product_code(code):
            return None
        try:
            response = self._http.get(f"/api/v2/product/{code}", params={"fields": _FIELDS})
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return parse_product(response.json())
        except (httpx.HTTPError, ValueError) as err:
            logger.warning("Product lookup for %s failed: %s", code, err)
            return None


def get_product_lookup() -> Generator[ProductLookup | None]:
    if not get_settings().product_lookup:
        yield None
        return
    lookup = ProductLookup()
    try:
        yield lookup
    finally:
        lookup.close()
