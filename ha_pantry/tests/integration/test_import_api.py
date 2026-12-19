"""Integration tests for /api/v1/import/preview and /api/v1/stock/bulk."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


def _areas(client: TestClient) -> dict[str, int]:
    return {a["name"]: a["id"] for a in client.get("/api/v1/areas").json()}


@pytest.mark.integration
def test_preview_text_resolves_areas(client: TestClient) -> None:
    areas = _areas(client)
    content = "Erbsen\nkühlschrank:\n2x Joghurt 24.12.2026\nDachboden:\nKartoffeln\n"
    rows = client.post(
        "/api/v1/import/preview",
        json={"format": "text", "content": content, "default_area_id": areas["Gefrierschrank"]},
    ).json()

    assert [(r["name"], r["area_id"], r["unknown_area"]) for r in rows] == [
        ("Erbsen", areas["Gefrierschrank"], None),
        ("Joghurt", areas["Kühlschrank"], None),
        ("Kartoffeln", areas["Gefrierschrank"], "Dachboden"),
    ]
    assert rows[1]["quantity"] == 2.0
    assert rows[1]["best_before"] == "2026-12-24"


@pytest.mark.integration
def test_preview_csv_without_default_area(client: TestClient) -> None:
    content = "Artikel;Menge;Mindestbestand\nReis;2;1\n"
    rows = client.post(
        "/api/v1/import/preview", json={"format": "csv", "content": content, "default_area_id": 999}
    ).json()
    assert rows == [
        {
            "name": "Reis",
            "quantity": 2.0,
            "unit": None,
            "area_id": None,
            "unknown_area": None,
            "best_before": None,
            "frozen_on": None,
            "min_quantity": 1.0,
            "note": None,
        }
    ]


@pytest.mark.integration
def test_preview_invalid_format(client: TestClient) -> None:
    assert (
        client.post("/api/v1/import/preview", json={"format": "xlsx", "content": "x"}).status_code
        == 422
    )


@pytest.mark.integration
def test_bulk_create_merges_and_keeps_details(client: TestClient) -> None:
    areas = _areas(client)
    freezer = areas["Gefrierschrank"]
    client.post("/api/v1/stock", json={"name": "Erbsen", "area_id": freezer, "quantity": 1})

    resp = client.post(
        "/api/v1/stock/bulk",
        json={
            "items": [
                {"name": "erbsen", "area_id": freezer, "quantity": 2},
                {
                    "name": "Reis",
                    "area_id": areas["Vorratsschrank"],
                    "quantity": 0,
                    "min_quantity": 1,
                    "note": "Basmati",
                },
            ]
        },
    )
    assert resp.status_code == 201
    created = {i["name"]: i for i in resp.json()}
    assert created["Erbsen"]["quantity"] == 3.0
    assert created["Reis"]["quantity"] == 0.0
    assert created["Reis"]["needs_restock"] is True
    assert created["Reis"]["note"] == "Basmati"
    assert len(client.get("/api/v1/stock").json()) == 2


@pytest.mark.integration
def test_bulk_create_unknown_area_rolls_back(client: TestClient) -> None:
    freezer = _areas(client)["Gefrierschrank"]
    resp = client.post(
        "/api/v1/stock/bulk",
        json={
            "items": [
                {"name": "Erbsen", "area_id": freezer},
                {"name": "Mais", "area_id": 999},
            ]
        },
    )
    assert resp.status_code == 422
    assert client.get("/api/v1/stock").json() == []


@pytest.mark.integration
def test_bulk_create_empty_rejected(client: TestClient) -> None:
    assert client.post("/api/v1/stock/bulk", json={"items": []}).status_code == 422
