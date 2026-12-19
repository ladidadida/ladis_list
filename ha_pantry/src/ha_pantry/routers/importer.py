"""API router for /api/v1/import and /api/v1/stock/bulk."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..database import get_session
from ..models.importer import ImportPreviewRequest, ImportRow, StockBulkCreate
from ..models.stock import StockRead
from ..services import importer as svc
from ..services import stock as stock_svc

router = APIRouter(tags=["import"])


@router.post("/import/preview", response_model=list[ImportRow])
def post_preview(
    data: ImportPreviewRequest, session: Session = Depends(get_session)
) -> list[ImportRow]:
    return svc.preview(session, data)


@router.post("/stock/bulk", response_model=list[StockRead], status_code=201)
def post_bulk(data: StockBulkCreate, session: Session = Depends(get_session)) -> list[StockRead]:
    try:
        return svc.create_bulk(session, data)
    except stock_svc.UnknownAreaError:
        session.rollback()
        raise HTTPException(status_code=422, detail="Unknown area_id") from None
