"""API router for /api/v1/shopping (bridge to the Shopping List add-on)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from ..database import get_session
from ..models.shopping import ShoppingItemRef, ShoppingListRef, ShoppingStatus, Suggestion
from ..models.stock import PutAwayRequest, PutAwayResult
from ..services import shopping as svc
from ..services import stock as stock_svc

router = APIRouter(tags=["shopping"])

_UNAVAILABLE = HTTPException(status_code=502, detail="Shopping List not reachable")
Client = svc.ShoppingListClient


@router.get("/shopping/status", response_model=ShoppingStatus)
def get_status(client: Client = Depends(svc.get_shopping_client)) -> ShoppingStatus:
    return ShoppingStatus(available=svc.is_available(client), url=client.base_url)


@router.get("/shopping/lists", response_model=list[ShoppingListRef])
def get_lists(client: Client = Depends(svc.get_shopping_client)) -> list[ShoppingListRef]:
    try:
        return client.lists()
    except svc.ShoppingListUnavailableError:
        raise _UNAVAILABLE from None


@router.get("/shopping/items", response_model=list[ShoppingItemRef])
def get_items(
    list_id: int,
    checked: bool | None = Query(default=None),
    client: Client = Depends(svc.get_shopping_client),
) -> list[ShoppingItemRef]:
    try:
        return client.items(list_id, checked)
    except svc.ShoppingListUnavailableError:
        raise _UNAVAILABLE from None


@router.post("/shopping/put-away", response_model=PutAwayResult)
def post_put_away(
    data: PutAwayRequest,
    session: Session = Depends(get_session),
    client: Client = Depends(svc.get_shopping_client),
) -> PutAwayResult:
    try:
        return svc.put_away(session, client, data)
    except stock_svc.UnknownAreaError:
        session.rollback()
        raise HTTPException(status_code=422, detail="Unknown area_id") from None


@router.get("/suggestions", response_model=list[Suggestion])
def get_suggestions(
    q: str = Query(default="", max_length=200),
    session: Session = Depends(get_session),
    client: Client = Depends(svc.get_shopping_client),
) -> list[Suggestion]:
    return svc.suggest(session, client, q)
