"""Integration tests for /api/v1/areas."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
def test_generic_default_areas_seeded(client: TestClient) -> None:
    areas = client.get("/api/v1/areas").json()
    assert [(a["name"], a["is_freezer"]) for a in areas] == [
        ("Gefrierschrank", True),
        ("Kühlschrank", False),
        ("Vorratsschrank", False),
    ]


@pytest.mark.integration
def test_create_update_reorder_delete_area(client: TestClient) -> None:
    area = client.post("/api/v1/areas", json={"name": "Kühlschrank", "sort_order": 9}).json()
    assert area["is_freezer"] is False

    renamed = client.patch(f"/api/v1/areas/{area['id']}", json={"name": "Kühlschrank Küche"})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Kühlschrank Küche"

    assert (
        client.patch(
            "/api/v1/areas/reorder", json=[{"id": area["id"], "sort_order": -1}]
        ).status_code
        == 204
    )
    assert client.get("/api/v1/areas").json()[0]["id"] == area["id"]

    assert client.delete(f"/api/v1/areas/{area['id']}").status_code == 204
    assert client.delete(f"/api/v1/areas/{area['id']}").status_code == 404
    assert client.patch(f"/api/v1/areas/{area['id']}", json={"name": "x"}).status_code == 404


@pytest.mark.integration
def test_area_with_items_cannot_be_deleted(client: TestClient) -> None:
    area_id = client.get("/api/v1/areas").json()[0]["id"]
    client.post("/api/v1/stock", json={"name": "Erbsen", "area_id": area_id})
    assert client.delete(f"/api/v1/areas/{area_id}").status_code == 422


@pytest.mark.integration
def test_create_area_empty_name_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/areas", json={"name": ""}).status_code == 422
