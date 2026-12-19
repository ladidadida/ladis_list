"""Startup conversion of existing data into markers and suggestions."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from ha_shopping_list.app import create_app
from ha_shopping_list.models.item import ItemDB


@pytest.mark.integration
def test_existing_items_migrated_on_startup(engine, session: Session) -> None:
    session.add(ItemDB(name="Milch (A)"))
    session.add(ItemDB(name="Brot (C)"))
    session.commit()

    with TestClient(create_app()) as client:
        angebot = client.get("/api/v1/markers").json()[0]["id"]
        items = {i["name"]: i["marker_ids"] for i in client.get("/api/v1/items").json()}
        suggested = {s["name"] for s in client.get("/api/v1/suggestions").json()}

    assert items == {"Milch": [angebot], "Brot (C)": []}
    assert suggested == {"Milch", "Brot (C)"}
