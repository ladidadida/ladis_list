"""Talking to the Shopping List add-on and moving items between list and stock."""

from __future__ import annotations

import logging
import socket
from collections.abc import Generator
from typing import Any

import httpx
from sqlmodel import Session

from ..models.shopping import ShoppingAddResult, ShoppingItemRef, ShoppingListRef, Suggestion
from ..models.stock import PutAwayRequest, PutAwayResult, StockDB
from ..settings import get_settings
from . import stock as stock_svc
from .parsing import shopping_list_url

logger = logging.getLogger(__name__)

TIMEOUT = 5.0


class ShoppingListUnavailableError(Exception):
    pass


class ShoppingListClient:
    def __init__(
        self, base_url: str, api_key: str = "", transport: httpx.BaseTransport | None = None
    ):
        headers = {"X-API-Key": api_key} if api_key else {}
        self.base_url = base_url
        self._http = httpx.Client(
            base_url=f"{base_url}/api/v1", headers=headers, timeout=TIMEOUT, transport=transport
        )

    def close(self) -> None:
        self._http.close()

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self._http.request(method, path, **kwargs)
            response.raise_for_status()
        except httpx.HTTPError as err:
            logger.warning("Shopping List request %s %s failed: %s", method, path, err)
            raise ShoppingListUnavailableError from err
        return response

    def lists(self) -> list[ShoppingListRef]:
        data = self._request("GET", "/lists").json()
        return [ShoppingListRef.model_validate(d) for d in data]

    def items(self, list_id: int, checked: bool | None = None) -> list[ShoppingItemRef]:
        params: dict[str, Any] = {"list_id": list_id}
        if checked is not None:
            params["checked"] = str(checked).lower()
        data = self._request("GET", "/items", params=params).json()
        return [ShoppingItemRef.model_validate(d) for d in data]

    def add_item(self, name: str, quantity: str | None, list_id: int) -> ShoppingItemRef:
        body: dict[str, Any] = {"name": name, "list_id": list_id}
        if quantity:
            body["quantity"] = quantity
        return ShoppingItemRef.model_validate(self._request("POST", "/items", json=body).json())

    def delete_item(self, item_id: int) -> None:
        self._request("DELETE", f"/items/{item_id}")

    def suggestions(self, query: str) -> list[str]:
        data = self._request("GET", "/suggestions", params={"q": query}).json()
        return [d["name"] for d in data]


def get_shopping_client() -> Generator[ShoppingListClient]:
    settings = get_settings()
    client = ShoppingListClient(
        shopping_list_url(settings.shopping_list_url, socket.gethostname()),
        settings.shopping_list_api_key,
    )
    try:
        yield client
    finally:
        client.close()


def is_available(client: ShoppingListClient) -> bool:
    try:
        client.lists()
    except ShoppingListUnavailableError:
        return False
    return True


def resolve_list_id(client: ShoppingListClient, list_id: int | None) -> int:
    if list_id is not None:
        return list_id
    lists = client.lists()
    if not lists:
        raise ShoppingListUnavailableError
    return lists[0].id


def add_to_shopping(
    client: ShoppingListClient, name: str, quantity: str | None, list_id: int | None
) -> ShoppingAddResult:
    """Add ``name`` unless an unchecked entry with that name is already on the list."""
    target = resolve_list_id(client, list_id)
    key = name.strip().casefold()
    for existing in client.items(target, checked=False):
        if existing.name.strip().casefold() == key:
            return ShoppingAddResult(added=False, item=existing)
    return ShoppingAddResult(added=True, item=client.add_item(name.strip(), quantity, target))


def put_away(
    session: Session, client: ShoppingListClient, request: PutAwayRequest
) -> PutAwayResult:
    """Store entries in the pantry, then remove their source items from the list."""
    stored: list[StockDB] = [stock_svc.store(session, entry) for entry in request.entries]
    session.commit()
    for item in stored:
        session.refresh(item)

    removed = errors = 0
    for entry in request.entries:
        if entry.shopping_item_id is None:
            continue
        try:
            client.delete_item(entry.shopping_item_id)
            removed += 1
        except ShoppingListUnavailableError:
            errors += 1
    unique = list({id(i): i for i in stored}.values())
    return PutAwayResult(
        stored=[stock_svc.to_read(i) for i in unique], removed_from_list=removed, list_errors=errors
    )


def suggest(
    session: Session, client: ShoppingListClient, query: str, limit: int = 8
) -> list[Suggestion]:
    result = [
        Suggestion(name=n, source="stock") for n in stock_svc.names_matching(session, query, limit)
    ]
    seen = {s.name.casefold() for s in result}
    try:
        remote = client.suggestions(query) if query.strip() else []
    except ShoppingListUnavailableError:
        remote = []
    for name in remote:
        if name.casefold() not in seen:
            seen.add(name.casefold())
            result.append(Suggestion(name=name, source="shopping"))
    return result[:limit]
