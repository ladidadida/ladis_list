"""Integration tests for /api/v1/barcodes."""

from __future__ import annotations

from collections.abc import Generator

from conftest import FakeOpenFoodFacts
from fastapi.testclient import TestClient

from ha_pantry.services.products import ProductLookup, get_product_lookup

EAN = "4006040052906"


def _area(client: TestClient, name: str = "Regal") -> int:
    return client.post("/api/v1/areas", json={"name": name}).json()["id"]


def test_unknown_code_without_product_data(client: TestClient) -> None:
    response = client.get("/api/v1/barcodes/lookup", params={"code": EAN})
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == EAN
    assert body["name"] is None
    assert body["source"] is None
    assert body["stock"] == []


def test_lookup_uses_open_food_facts(client: TestClient, off: FakeOpenFoodFacts) -> None:
    off.products[EAN] = {"product_name_de": "Haferflocken", "brands": "Acme", "quantity": "500 g"}
    body = client.get("/api/v1/barcodes/lookup", params={"code": EAN}).json()
    assert body["name"] == "Haferflocken"
    assert body["source"] == "openfoodfacts"
    assert body["brand"] == "Acme"
    assert body["package"] == "500 g"


def test_lookup_skips_open_food_facts_for_non_product_codes(
    client: TestClient, off: FakeOpenFoodFacts
) -> None:
    body = client.get("/api/v1/barcodes/lookup", params={"code": "https://example.org/x"}).json()
    assert body["name"] is None
    assert off.requested == []


def test_lookup_survives_open_food_facts_outage(client: TestClient, off: FakeOpenFoodFacts) -> None:
    off.online = False
    response = client.get("/api/v1/barcodes/lookup", params={"code": EAN})
    assert response.status_code == 200
    assert response.json()["name"] is None


def test_saved_barcode_wins_and_returns_matching_stock(
    client: TestClient, off: FakeOpenFoodFacts
) -> None:
    off.products[EAN] = {"product_name": "Rolled oats"}
    area = _area(client)
    saved = client.put(
        "/api/v1/barcodes", json={"code": "4006040 052906", "name": "Haferflocken", "area_id": area}
    )
    assert saved.status_code == 200
    assert saved.json()["code"] == EAN
    client.post("/api/v1/stock", json={"name": "haferflocken", "area_id": area, "quantity": 2})
    client.post("/api/v1/stock", json={"name": "Hafermilch", "area_id": area})

    body = client.get("/api/v1/barcodes/lookup", params={"code": EAN}).json()
    assert body["name"] == "Haferflocken"
    assert body["source"] == "local"
    assert body["area_id"] == area
    assert [s["quantity"] for s in body["stock"]] == [2]
    assert off.requested == []


def test_save_updates_existing_mapping(client: TestClient) -> None:
    first = client.put("/api/v1/barcodes", json={"code": EAN, "name": "Hafer"}).json()
    second = client.put(
        "/api/v1/barcodes", json={"code": EAN, "name": "Haferflocken", "unit": "Packung"}
    ).json()
    assert second["id"] == first["id"]
    listed = client.get("/api/v1/barcodes").json()
    assert [(b["name"], b["unit"]) for b in listed] == [("Haferflocken", "Packung")]


def test_save_drops_unknown_area(client: TestClient) -> None:
    saved = client.put("/api/v1/barcodes", json={"code": EAN, "name": "X", "area_id": 999})
    assert saved.json()["area_id"] is None


def test_deleted_area_is_not_suggested(client: TestClient) -> None:
    area = _area(client, "Alt")
    client.put("/api/v1/barcodes", json={"code": EAN, "name": "X", "area_id": area})
    client.delete(f"/api/v1/areas/{area}")
    assert client.get("/api/v1/barcodes/lookup", params={"code": EAN}).json()["area_id"] is None


def test_delete_barcode(client: TestClient) -> None:
    saved = client.put("/api/v1/barcodes", json={"code": EAN, "name": "X"}).json()
    assert client.delete(f"/api/v1/barcodes/{saved['id']}").status_code == 204
    assert client.get("/api/v1/barcodes").json() == []
    assert client.delete(f"/api/v1/barcodes/{saved['id']}").status_code == 404


def test_validation(client: TestClient) -> None:
    assert client.get("/api/v1/barcodes/lookup", params={"code": ""}).status_code == 422
    assert client.put("/api/v1/barcodes", json={"code": EAN, "name": ""}).status_code == 422


def test_lookup_disabled(client: TestClient, off: FakeOpenFoodFacts) -> None:
    def disabled() -> Generator[ProductLookup | None]:
        yield None

    off.products[EAN] = {"product_name": "Haferflocken"}
    client.app.dependency_overrides[get_product_lookup] = disabled  # type: ignore[attr-defined]
    assert client.get("/api/v1/barcodes/lookup", params={"code": EAN}).json()["name"] is None
    assert off.requested == []
