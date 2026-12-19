"""Integration tests for /api/v1/stock."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient


def _area(client: TestClient, index: int = 0) -> int:
    return client.get("/api/v1/areas").json()[index]["id"]


@pytest.mark.integration
def test_stock_empty(client: TestClient) -> None:
    assert client.get("/api/v1/stock").json() == []


@pytest.mark.integration
def test_create_full_item(client: TestClient) -> None:
    payload = {
        "name": "Bolognese",
        "area_id": _area(client),
        "quantity": 4,
        "unit": "Portionen",
        "best_before": "2027-06-30",
        "frozen_on": "2026-12-01",
        "min_quantity": 2,
        "note": "vom Sonntag",
    }
    resp = client.post("/api/v1/stock", json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert {k: body[k] for k in payload} == payload | {"quantity": 4.0, "min_quantity": 2.0}
    assert body["needs_restock"] is False


@pytest.mark.integration
@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "area_id": 1},
        {"name": "x", "area_id": 1, "quantity": -1},
        {"name": "x", "area_id": 999},
        {"name": "x"},
    ],
)
def test_create_invalid(client: TestClient, payload: dict[str, object]) -> None:
    assert client.post("/api/v1/stock", json=payload).status_code == 422


@pytest.mark.integration
def test_adjust_clamps_at_zero_and_flags_restock(client: TestClient) -> None:
    item = client.post(
        "/api/v1/stock",
        json={"name": "Tomaten", "area_id": _area(client, 2), "quantity": 2, "min_quantity": 2},
    ).json()

    after = client.post(f"/api/v1/stock/{item['id']}/adjust", json={"delta": -1}).json()
    assert after["quantity"] == 1
    assert after["needs_restock"] is True

    after = client.post(f"/api/v1/stock/{item['id']}/adjust", json={"delta": -5}).json()
    assert after["quantity"] == 0

    restock = client.get("/api/v1/stock?needs_restock=true").json()
    assert [i["id"] for i in restock] == [item["id"]]
    assert client.post("/api/v1/stock/999/adjust", json={"delta": 1}).status_code == 404


@pytest.mark.integration
def test_update_and_delete(client: TestClient) -> None:
    item = client.post("/api/v1/stock", json={"name": "Erbsen", "area_id": _area(client)}).json()

    moved = client.patch(
        f"/api/v1/stock/{item['id']}", json={"area_id": _area(client, 1), "note": "Beutel"}
    ).json()
    assert moved["area_id"] == _area(client, 1)
    assert moved["note"] == "Beutel"

    assert client.patch(f"/api/v1/stock/{item['id']}", json={"area_id": 999}).status_code == 422
    assert client.delete(f"/api/v1/stock/{item['id']}").status_code == 204
    assert client.delete(f"/api/v1/stock/{item['id']}").status_code == 404
    assert client.patch(f"/api/v1/stock/{item['id']}", json={"name": "x"}).status_code == 404


@pytest.mark.integration
def test_filter_by_area_and_expiry(client: TestClient) -> None:
    today = date.today()
    area = _area(client)
    soon = client.post(
        "/api/v1/stock",
        json={"name": "Joghurt", "area_id": area, "best_before": str(today + timedelta(days=2))},
    ).json()
    client.post(
        "/api/v1/stock",
        json={"name": "Reis", "area_id": area, "best_before": str(today + timedelta(days=200))},
    )
    client.post(
        "/api/v1/stock",
        json={
            "name": "Leer",
            "area_id": area,
            "quantity": 0,
            "best_before": str(today - timedelta(days=1)),
        },
    )
    client.post("/api/v1/stock", json={"name": "Mais", "area_id": _area(client, 2)})

    expiring = client.get("/api/v1/stock?expiring_within_days=7").json()
    assert [i["id"] for i in expiring] == [soon["id"]]
    assert len(client.get(f"/api/v1/stock?area_id={area}").json()) == 3
