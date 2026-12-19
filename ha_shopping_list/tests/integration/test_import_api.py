"""Integration tests for /api/v1/import/preview and /api/v1/items/bulk."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _angebot_id(client: TestClient) -> int:
    return next(m["id"] for m in client.get("/api/v1/markers").json() if m["short"] == "A")


@pytest.mark.integration
def test_preview_text(client: TestClient) -> None:
    angebot = _angebot_id(client)
    resp = client.post(
        "/api/v1/import/preview",
        json={"format": "text", "content": "- 2x Milch (A)\nBrot (C)\n\n"},
    )
    assert resp.status_code == 200
    rows = resp.json()
    assert [(r["name"], r["quantity"], r["marker_ids"]) for r in rows] == [
        ("Milch", "2x", [angebot]),
        ("Brot (C)", None, []),
    ]


@pytest.mark.integration
def test_preview_csv_resolves_categories(client: TestClient) -> None:
    cat = client.post("/api/v1/categories", json={"name": "Kühlregal"}).json()
    content = "Artikel;Menge;Kategorie\nJoghurt;4;kühlregal\nSeife;;Drogerie\n"
    rows = client.post("/api/v1/import/preview", json={"format": "csv", "content": content}).json()

    assert rows[0]["category_id"] == cat["id"]
    assert rows[0]["unknown_category"] is None
    assert rows[1]["category_id"] is None
    assert rows[1]["unknown_category"] == "Drogerie"


@pytest.mark.integration
def test_preview_uses_remembered_category(client: TestClient) -> None:
    cat = client.post("/api/v1/categories", json={"name": "Backstube"}).json()
    client.post("/api/v1/items", json={"name": "Brot", "category_id": cat["id"]})
    rows = client.post("/api/v1/import/preview", json={"format": "text", "content": "brot"}).json()
    assert rows[0]["category_id"] == cat["id"]


@pytest.mark.integration
def test_preview_invalid_format(client: TestClient) -> None:
    resp = client.post("/api/v1/import/preview", json={"format": "xlsx", "content": "x"})
    assert resp.status_code == 422


@pytest.mark.integration
def test_bulk_create(client: TestClient) -> None:
    lst = client.post("/api/v1/lists", json={"name": "Import"}).json()
    angebot = _angebot_id(client)
    resp = client.post(
        "/api/v1/items/bulk",
        json={
            "list_id": lst["id"],
            "items": [
                {"name": "Milch", "quantity": "2x", "marker_ids": [angebot]},
                {"name": "Brot"},
            ],
        },
    )
    assert resp.status_code == 201
    created = resp.json()
    assert [(i["name"], i["list_id"], i["marker_ids"]) for i in created] == [
        ("Milch", lst["id"], [angebot]),
        ("Brot", lst["id"], []),
    ]
    listed = client.get(f"/api/v1/items?list_id={lst['id']}").json()
    assert len(listed) == 2
    assert [s["name"] for s in client.get("/api/v1/suggestions?q=milch").json()] == ["Milch"]


@pytest.mark.integration
def test_bulk_create_empty_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/items/bulk", json={"items": []}).status_code == 422
