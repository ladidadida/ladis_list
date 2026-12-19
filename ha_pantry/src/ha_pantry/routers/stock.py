"""API router for /api/v1/stock."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from ..database import get_session
from ..models.shopping import ShoppingAddResult
from ..models.stock import StockAdjust, StockCreate, StockRead, StockUpdate, ToShoppingRequest
from ..services import shopping
from ..services import stock as svc

router = APIRouter(prefix="/stock", tags=["stock"])

_UNKNOWN_AREA = HTTPException(status_code=422, detail="Unknown area_id")
_NOT_FOUND = HTTPException(status_code=404, detail="Stock item not found")


@router.get("", response_model=list[StockRead])
def get_stock(
    area_id: int | None = Query(default=None),
    expiring_within_days: int | None = Query(default=None, ge=0, le=3650),
    needs_restock: bool | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[StockRead]:
    return svc.list_stock(session, area_id, expiring_within_days, needs_restock)


@router.post("", response_model=StockRead, status_code=201)
def post_stock(data: StockCreate, session: Session = Depends(get_session)) -> StockRead:
    try:
        return svc.create_stock(session, data)
    except svc.UnknownAreaError:
        raise _UNKNOWN_AREA from None


@router.patch("/{item_id}", response_model=StockRead)
def patch_stock(
    item_id: int, data: StockUpdate, session: Session = Depends(get_session)
) -> StockRead:
    try:
        item = svc.update_stock(session, item_id, data)
    except svc.UnknownAreaError:
        raise _UNKNOWN_AREA from None
    if item is None:
        raise _NOT_FOUND
    return item


@router.post("/{item_id}/adjust", response_model=StockRead)
def post_adjust(
    item_id: int, data: StockAdjust, session: Session = Depends(get_session)
) -> StockRead:
    item = svc.adjust_stock(session, item_id, data)
    if item is None:
        raise _NOT_FOUND
    return item


@router.delete("/{item_id}", status_code=204)
def delete_stock(item_id: int, session: Session = Depends(get_session)) -> None:
    if not svc.delete_stock(session, item_id):
        raise _NOT_FOUND


@router.post("/{item_id}/to-shopping", response_model=ShoppingAddResult)
def post_to_shopping(
    item_id: int,
    data: ToShoppingRequest,
    session: Session = Depends(get_session),
    client: shopping.ShoppingListClient = Depends(shopping.get_shopping_client),
) -> ShoppingAddResult:
    item = svc.get_stock(session, item_id)
    if item is None:
        raise _NOT_FOUND
    try:
        return shopping.add_to_shopping(client, item.name, data.quantity, data.list_id)
    except shopping.ShoppingListUnavailableError:
        raise HTTPException(status_code=502, detail="Shopping List not reachable") from None
