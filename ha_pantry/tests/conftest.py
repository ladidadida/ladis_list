"""Shared pytest fixtures for ha_pantry tests."""

from __future__ import annotations

import json
from collections.abc import Generator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

import ha_pantry.database as db_module
from ha_pantry.app import create_app
from ha_pantry.database import get_session
from ha_pantry.services.products import ProductLookup, get_product_lookup
from ha_pantry.services.shopping import ShoppingListClient, get_shopping_client


@pytest.fixture
def sample_workspace(tmp_path: Path) -> Path:
    """Create a temporary workspace for CLI and config tests."""
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    return workspace


@dataclass
class FakeShoppingList:
    """In-memory stand-in for the Shopping List add-on's REST API."""

    lists: list[dict[str, Any]] = field(
        default_factory=lambda: [{"id": 1, "name": "Einkaufsliste", "sort_order": 0}]
    )
    items: list[dict[str, Any]] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    online: bool = True
    api_keys: list[str] = field(default_factory=list)
    _next_id: int = 1

    def add(self, name: str, list_id: int = 1, checked: bool = False, quantity: str | None = None):
        item = {
            "id": self._next_id,
            "name": name,
            "quantity": quantity,
            "checked": checked,
            "list_id": list_id,
        }
        self._next_id += 1
        self.items.append(item)
        return item

    def handle(self, request: httpx.Request) -> httpx.Response:
        if not self.online:
            raise httpx.ConnectError("offline", request=request)
        self.api_keys.append(request.headers.get("X-API-Key", ""))
        path = request.url.path.removeprefix("/api/v1")
        params = request.url.params
        if request.method == "GET" and path == "/lists":
            return httpx.Response(200, json=self.lists)
        if request.method == "GET" and path == "/items":
            result = [i for i in self.items if i["list_id"] == int(params["list_id"])]
            if "checked" in params:
                result = [i for i in result if i["checked"] == (params["checked"] == "true")]
            return httpx.Response(200, json=result)
        if request.method == "POST" and path == "/items":
            body = json.loads(request.content)
            return httpx.Response(
                201, json=self.add(body["name"], body["list_id"], quantity=body.get("quantity"))
            )
        if request.method == "DELETE" and path.startswith("/items/"):
            item_id = int(path.rsplit("/", 1)[1])
            before = len(self.items)
            self.items = [i for i in self.items if i["id"] != item_id]
            return httpx.Response(204 if len(self.items) < before else 404)
        if request.method == "GET" and path == "/suggestions":
            q = params.get("q", "").casefold()
            return httpx.Response(
                200, json=[{"name": n} for n in self.suggestions if q in n.casefold()]
            )
        return httpx.Response(404)


@dataclass
class FakeOpenFoodFacts:
    """Serves ``/api/v2/product/{code}`` from a dict of products."""

    products: dict[str, dict[str, Any]] = field(default_factory=dict)
    online: bool = True
    requested: list[str] = field(default_factory=list)

    def handle(self, request: httpx.Request) -> httpx.Response:
        if not self.online:
            raise httpx.ConnectError("offline", request=request)
        code = request.url.path.rsplit("/", 1)[1]
        self.requested.append(code)
        if code not in self.products:
            return httpx.Response(404, json={"code": code, "status": 0})
        return httpx.Response(200, json={"code": code, "status": 1, "product": self.products[code]})


@pytest.fixture(name="engine")
def engine_fixture():
    """In-memory SQLite engine shared across the test via StaticPool."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(test_engine)

    # Patch the module-level engine so lifespan helpers also use this engine.
    original = db_module._engine
    db_module._engine = test_engine
    yield test_engine
    db_module._engine = original
    SQLModel.metadata.drop_all(test_engine)


@pytest.fixture(name="session")
def session_fixture(engine) -> Generator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture(name="shopping")
def shopping_fixture() -> FakeShoppingList:
    return FakeShoppingList()


@pytest.fixture(name="off")
def off_fixture() -> FakeOpenFoodFacts:
    return FakeOpenFoodFacts()


@pytest.fixture(name="client")
def client_fixture(
    engine, session: Session, shopping: FakeShoppingList, off: FakeOpenFoodFacts
) -> Generator[TestClient]:
    def override_get_session() -> Generator[Session]:
        yield session

    def override_shopping_client() -> Generator[ShoppingListClient]:
        client = ShoppingListClient(
            "http://shopping.test", "key", transport=httpx.MockTransport(shopping.handle)
        )
        yield client
        client.close()

    def override_product_lookup() -> Generator[ProductLookup]:
        lookup = ProductLookup("http://off.test", transport=httpx.MockTransport(off.handle))
        yield lookup
        lookup.close()

    app = create_app()
    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_shopping_client] = override_shopping_client
    app.dependency_overrides[get_product_lookup] = override_product_lookup
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()
