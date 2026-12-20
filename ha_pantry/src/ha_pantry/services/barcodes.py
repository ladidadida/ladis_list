"""Remembered barcodes and scan lookups."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlmodel import Session, col, select

from ..models.area import AreaDB
from ..models.barcode import BarcodeDB, BarcodeRead, BarcodeSave, ScanResult
from ..models.stock import StockDB
from . import stock as stock_svc
from .products import ProductLookup


def normalize_code(code: str) -> str:
    code = code.strip()
    compact = code.replace(" ", "").replace("-", "")
    return compact if compact.isdigit() else code


def _get(session: Session, code: str) -> BarcodeDB | None:
    return session.exec(select(BarcodeDB).where(BarcodeDB.code == code)).first()


def list_barcodes(session: Session) -> list[BarcodeRead]:
    rows = session.exec(select(BarcodeDB).order_by(col(BarcodeDB.name))).all()
    return [BarcodeRead.model_validate(r) for r in rows]


def save(session: Session, data: BarcodeSave) -> BarcodeRead:
    code = normalize_code(data.code)
    area_id = data.area_id if data.area_id and session.get(AreaDB, data.area_id) else None
    row = _get(session, code) or BarcodeDB(code=code, name=data.name, updated_at=_now())
    row.name = data.name.strip()
    row.unit = data.unit
    row.area_id = area_id
    row.updated_at = _now()
    session.add(row)
    session.commit()
    session.refresh(row)
    return BarcodeRead.model_validate(row)


def delete(session: Session, barcode_id: int) -> bool:
    row = session.get(BarcodeDB, barcode_id)
    if row is None:
        return False
    session.delete(row)
    session.commit()
    return True


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def _stock_named(session: Session, name: str) -> list[StockDB]:
    key = name.strip().casefold()
    rows = session.exec(select(StockDB).order_by(col(StockDB.best_before))).all()
    return [r for r in rows if r.name.strip().casefold() == key]


def lookup(session: Session, code: str, products: ProductLookup | None) -> ScanResult:
    code = normalize_code(code)
    result = ScanResult(code=code)
    known = _get(session, code)
    if known is not None:
        area_id = known.area_id if known.area_id and session.get(AreaDB, known.area_id) else None
        result = ScanResult(
            code=code, name=known.name, unit=known.unit, area_id=area_id, source="local"
        )
    elif products is not None and (info := products.find(code)) is not None:
        result = ScanResult(
            code=code,
            name=info.name,
            source="openfoodfacts",
            brand=info.brand,
            package=info.package,
        )
    if result.name:
        result.stock = [stock_svc.to_read(r) for r in _stock_named(session, result.name)]
    return result
