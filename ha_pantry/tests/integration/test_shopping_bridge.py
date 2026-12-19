"""Integration tests for the bridge to the Shopping List add-on."""

from __future__ import annotations

import pytest
from conftest import FakeShoppingList
from fastapi.testclient import TestClient


def _area(client: TestClient, index: int = 0) -> int:
    return client.get("/api/v1/areas").json()[index]["id"]


@pytest.mark.integration
def test_status_and_lists(client: TestClient, shopping: FakeShoppingList) -> None:
    status = client.get("/api/v1/shopping/status").json()
    assert status == {"available": True, "url": "http://shopping.test"}
    assert client.get("/api/v1/shopping/lists").json() == [{"id": 1, "name": "Einkaufsliste"}]
    assert set(shopping.api_keys) == {"key"}


@pytest.mark.integration
def test_unreachable_shopping_list(client: TestClient, shopping: FakeShoppingList) -> None:
    shopping.online = False
    assert client.get("/api/v1/shopping/status").json()["available"] is False
    assert client.get("/api/v1/shopping/lists").status_code == 502
    assert client.get("/api/v1/shopping/items?list_id=1").status_code == 502


@pytest.mark.integration
def test_to_shopping_adds_once(client: TestClient, shopping: FakeShoppingList) -> None:
    item = client.post("/api/v1/stock", json={"name": "Erbsen", "area_id": _area(client)}).json()

    first = client.post(f"/api/v1/stock/{item['id']}/to-shopping", json={"quantity": "2x"})
    assert first.status_code == 200
    assert first.json()["added"] is True
    assert (shopping.items[0]["name"], shopping.items[0]["quantity"]) == ("Erbsen", "2x")

    second = client.post(f"/api/v1/stock/{item['id']}/to-shopping", json={}).json()
    assert second["added"] is False
    assert len(shopping.items) == 1


@pytest.mark.integration
def test_to_shopping_errors(client: TestClient, shopping: FakeShoppingList) -> None:
    assert client.post("/api/v1/stock/999/to-shopping", json={}).status_code == 404
    item = client.post("/api/v1/stock", json={"name": "Mais", "area_id": _area(client)}).json()
    shopping.online = False
    assert client.post(f"/api/v1/stock/{item['id']}/to-shopping", json={}).status_code == 502


@pytest.mark.integration
def test_put_away_merges_and_removes_from_list(
    client: TestClient, shopping: FakeShoppingList
) -> None:
    freezer = _area(client)
    client.post(
        "/api/v1/stock",
        json={"name": "Erbsen", "area_id": freezer, "quantity": 1, "frozen_on": "2026-12-19"},
    )
    peas = shopping.add("erbsen", checked=True, quantity="2x")
    corn = shopping.add("Mais", checked=True)
    keep = shopping.add("Milch")

    checked = client.get("/api/v1/shopping/items?list_id=1&checked=true").json()
    assert [i["id"] for i in checked] == [peas["id"], corn["id"]]

    resp = client.post(
        "/api/v1/shopping/put-away",
        json={
            "entries": [
                {
                    "shopping_item_id": peas["id"],
                    "name": "erbsen",
                    "area_id": freezer,
                    "quantity": 2,
                    "frozen_on": "2026-12-19",
                },
                {"shopping_item_id": corn["id"], "name": "Mais", "area_id": _area(client, 2)},
            ]
        },
    )
    assert resp.status_code == 200
    result = resp.json()
    assert result["removed_from_list"] == 2
    assert result["list_errors"] == 0
    assert sorted((i["name"], i["quantity"]) for i in result["stored"]) == [
        ("Erbsen", 3.0),
        ("Mais", 1.0),
    ]
    assert [i["id"] for i in shopping.items] == [keep["id"]]
    assert len(client.get("/api/v1/stock").json()) == 2


@pytest.mark.integration
def test_put_away_keeps_stock_when_list_offline(
    client: TestClient, shopping: FakeShoppingList
) -> None:
    item = shopping.add("Mais", checked=True)
    shopping.online = False
    result = client.post(
        "/api/v1/shopping/put-away",
        json={
            "entries": [{"shopping_item_id": item["id"], "name": "Mais", "area_id": _area(client)}]
        },
    ).json()
    assert result["list_errors"] == 1
    assert len(client.get("/api/v1/stock").json()) == 1


@pytest.mark.integration
def test_put_away_unknown_area(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/shopping/put-away", json={"entries": [{"name": "Mais", "area_id": 999}]}
    )
    assert resp.status_code == 422
    assert client.get("/api/v1/stock").json() == []


@pytest.mark.integration
def test_suggestions_merge_stock_and_shopping(
    client: TestClient, shopping: FakeShoppingList
) -> None:
    client.post("/api/v1/stock", json={"name": "Erbsen", "area_id": _area(client)})
    shopping.suggestions = ["erbsen", "Erdbeeren", "Milch"]

    result = client.get("/api/v1/suggestions?q=er").json()
    assert result == [
        {"name": "Erbsen", "source": "stock"},
        {"name": "Erdbeeren", "source": "shopping"},
    ]

    shopping.online = False
    assert client.get("/api/v1/suggestions?q=er").json() == [{"name": "Erbsen", "source": "stock"}]
