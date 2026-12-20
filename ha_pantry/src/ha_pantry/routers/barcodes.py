"""API router for /api/v1/barcodes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from ..database import get_session
from ..models.barcode import CODE_MAX_LENGTH, BarcodeRead, BarcodeSave, ScanResult
from ..services import barcodes as svc
from ..services.products import ProductLookup, get_product_lookup

router = APIRouter(prefix="/barcodes", tags=["barcodes"])


@router.get("", response_model=list[BarcodeRead])
def get_barcodes(session: Session = Depends(get_session)) -> list[BarcodeRead]:
    return svc.list_barcodes(session)


@router.get("/lookup", response_model=ScanResult)
def get_lookup(
    code: str = Query(min_length=1, max_length=CODE_MAX_LENGTH),
    session: Session = Depends(get_session),
    products: ProductLookup | None = Depends(get_product_lookup),
) -> ScanResult:
    return svc.lookup(session, code, products)


@router.put("", response_model=BarcodeRead)
def put_barcode(data: BarcodeSave, session: Session = Depends(get_session)) -> BarcodeRead:
    return svc.save(session, data)


@router.delete("/{barcode_id}", status_code=204)
def delete_barcode(barcode_id: int, session: Session = Depends(get_session)) -> None:
    if not svc.delete(session, barcode_id):
        raise HTTPException(status_code=404, detail="Barcode not found")
