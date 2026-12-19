"""Integration tests for /api/v1/markers and item markers."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _angebot_id(client: TestClient) -> int:
    markers = client.get("/api/v1/markers").json()
    return next(m["id"] for m in markers if m["short"] == "A")


@pytest.mark.integration
def test_default_marker_seeded(client: TestClient) -> None:
    markers = client.get("/api/v1/markers").json()
    assert [(m["name"], m["short"]) for m in markers] == [("Angebot", "A")]


@pytest.mark.integration
def test_create_update_delete_marker(client: TestClient) -> None:
    resp = client.post("/api/v1/markers", json={"name": "Coupon", "short": "C", "color": "#22c55e"})
    assert resp.status_code == 201
    marker_id = resp.json()["id"]

    resp = client.patch(f"/api/v1/markers/{marker_id}", json={"color": "#0000ff"})
    assert resp.status_code == 200
    assert resp.json()["color"] == "#0000ff"

    assert client.delete(f"/api/v1/markers/{marker_id}").status_code == 204
    assert client.delete(f"/api/v1/markers/{marker_id}").status_code == 404
    assert client.patch(f"/api/v1/markers/{marker_id}", json={"name": "x"}).status_code == 404


@pytest.mark.integration
@pytest.mark.parametrize(
    "payload",
    [
        {"name": "X", "short": "TOOLONG"},
        {"name": "X", "short": "X", "color": "red"},
        {"name": "", "short": "X"},
    ],
)
def test_create_marker_invalid(client: TestClient, payload: dict[str, str]) -> None:
    assert client.post("/api/v1/markers", json=payload).status_code == 422


@pytest.mark.integration
def test_item_marker_ids_set_and_cleared(client: TestClient) -> None:
    angebot = _angebot_id(client)
    item = client.post("/api/v1/items", json={"name": "Milch", "marker_ids": [angebot, 999]}).json()
    assert item["marker_ids"] == [angebot]

    updated = client.patch(f"/api/v1/items/{item['id']}", json={"marker_ids": []}).json()
    assert updated["marker_ids"] == []


@pytest.mark.integration
def test_trailing_code_becomes_marker(client: TestClient) -> None:
    angebot = _angebot_id(client)
    item = client.post("/api/v1/items", json={"name": "Milch (A) (C)"}).json()
    assert item["name"] == "Milch (C)"
    assert item["marker_ids"] == [angebot]

    renamed = client.patch(f"/api/v1/items/{item['id']}", json={"name": "Butter (a)"}).json()
    assert renamed["name"] == "Butter"
    assert renamed["marker_ids"] == [angebot]


@pytest.mark.integration
def test_unknown_code_stays_in_name(client: TestClient) -> None:
    item = client.post("/api/v1/items", json={"name": "Brot (C)"}).json()
    assert item["name"] == "Brot (C)"
    assert item["marker_ids"] == []


@pytest.mark.integration
def test_deleting_marker_removes_it_from_items(client: TestClient) -> None:
    angebot = _angebot_id(client)
    item = client.post("/api/v1/items", json={"name": "Milch", "marker_ids": [angebot]}).json()
    client.delete(f"/api/v1/markers/{angebot}")
    items = client.get("/api/v1/items").json()
    assert next(i for i in items if i["id"] == item["id"])["marker_ids"] == []
