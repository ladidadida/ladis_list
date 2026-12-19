"""Integration tests for /api/v1/suggestions and the suggestion service."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from ha_shopping_list.models.suggestion import SuggestionDB
from ha_shopping_list.services import suggestions


@pytest.mark.integration
def test_suggestions_empty(client: TestClient) -> None:
    assert client.get("/api/v1/suggestions?q=mil").json() == []


@pytest.mark.integration
def test_created_items_are_suggested(client: TestClient) -> None:
    cat = client.post("/api/v1/categories", json={"name": "Kühlregal"}).json()
    client.post("/api/v1/items", json={"name": "Milch", "category_id": cat["id"]})
    client.post("/api/v1/items", json={"name": "Buttermilch"})

    result = client.get("/api/v1/suggestions?q=MIL").json()
    assert [s["name"] for s in result] == ["Milch", "Buttermilch"]
    assert result[0]["category_id"] == cat["id"]


@pytest.mark.integration
def test_frequent_items_rank_first(client: TestClient) -> None:
    client.post("/api/v1/items", json={"name": "Bananen"})
    for _ in range(3):
        client.post("/api/v1/items", json={"name": "Brot"})

    result = client.get("/api/v1/suggestions?q=b").json()
    assert [s["name"] for s in result] == ["Brot", "Bananen"]
    assert result[0]["use_count"] == 3


@pytest.mark.integration
def test_remembered_category_applied_when_omitted(client: TestClient) -> None:
    cat = client.post("/api/v1/categories", json={"name": "Backwaren2"}).json()
    client.post("/api/v1/items", json={"name": "Brot", "category_id": cat["id"]})

    assert client.post("/api/v1/items", json={"name": "brot"}).json()["category_id"] == cat["id"]
    explicit = client.post("/api/v1/items", json={"name": "Brot", "category_id": None}).json()
    assert explicit["category_id"] is None


@pytest.mark.integration
def test_category_change_updates_suggestion(client: TestClient) -> None:
    cat = client.post("/api/v1/categories", json={"name": "Neu"}).json()
    item = client.post("/api/v1/items", json={"name": "Käse"}).json()
    client.patch(f"/api/v1/items/{item['id']}", json={"category_id": cat["id"]})

    result = client.get("/api/v1/suggestions?q=käse").json()
    assert result[0]["category_id"] == cat["id"]
    assert result[0]["use_count"] == 1


@pytest.mark.integration
def test_delete_suggestion(client: TestClient) -> None:
    client.post("/api/v1/items", json={"name": "Milhc"})
    suggestion_id = client.get("/api/v1/suggestions?q=milhc").json()[0]["id"]

    assert client.delete(f"/api/v1/suggestions/{suggestion_id}").status_code == 204
    assert client.get("/api/v1/suggestions?q=milhc").json() == []
    assert client.delete(f"/api/v1/suggestions/{suggestion_id}").status_code == 404


@pytest.mark.integration
def test_prune_only_above_threshold(session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(suggestions, "PRUNE_THRESHOLD", 3)
    now = datetime(2026, 12, 1)
    old = now - timedelta(days=100)
    suggestions.remember(session, "Alt einmal", None, now=old)
    suggestions.remember(session, "Alt oft", None, now=old)
    session.flush()
    suggestions.remember(session, "Alt oft", None, now=old)
    suggestions.remember(session, "Neu", None, now=now)
    session.commit()

    assert suggestions.prune(session, now=now) == 0

    suggestions.remember(session, "Noch neuer", None, now=now)
    session.commit()
    assert suggestions.prune(session, now=now) == 1

    names = set(session.exec(select(SuggestionDB.name)).all())
    assert names == {"Alt oft", "Neu", "Noch neuer"}


@pytest.mark.integration
def test_spelling_kept_on_add_and_updated_on_rename(client: TestClient) -> None:
    item = client.post("/api/v1/items", json={"name": "Milch"}).json()
    client.post("/api/v1/items", json={"name": "milch"})
    assert client.get("/api/v1/suggestions?q=milch").json()[0]["name"] == "Milch"

    client.patch(f"/api/v1/items/{item['id']}", json={"name": "MILCH"})
    assert client.get("/api/v1/suggestions?q=milch").json()[0]["name"] == "MILCH"
