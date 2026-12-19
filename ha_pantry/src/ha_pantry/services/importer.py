"""Import preview and bulk creation of stock items."""

from __future__ import annotations

from sqlmodel import Session

from ..models.importer import ImportPreviewRequest, ImportRow, StockBulkCreate
from ..models.stock import StockDB, StockRead
from . import areas as area_svc
from . import stock as stock_svc
from .parsing import parse_csv, parse_text


def preview(session: Session, request: ImportPreviewRequest) -> list[ImportRow]:
    parsed = parse_csv(request.content) if request.format == "csv" else parse_text(request.content)
    by_name = {a.name.casefold(): a.id for a in area_svc.list_areas(session)}
    default = request.default_area_id if request.default_area_id in by_name.values() else None

    rows: list[ImportRow] = []
    for row in parsed:
        area_id = default
        unknown = None
        if row.area:
            area_id = by_name.get(row.area.casefold(), default)
            if row.area.casefold() not in by_name:
                unknown = row.area[:100]
        rows.append(
            ImportRow(
                name=row.name,
                quantity=row.quantity,
                unit=row.unit,
                area_id=area_id,
                unknown_area=unknown,
                best_before=row.best_before,
                frozen_on=row.frozen_on,
                min_quantity=row.min_quantity,
                note=row.note,
            )
        )
    return rows


def create_bulk(session: Session, data: StockBulkCreate) -> list[StockRead]:
    """Store all items (merging equal entries like put-away) in one transaction."""
    stored: list[StockDB] = []
    for entry in data.items:
        item = stock_svc.store(session, entry)
        if entry.min_quantity is not None:
            item.min_quantity = entry.min_quantity
        if entry.note:
            item.note = entry.note
        stored.append(item)
    session.commit()
    unique = list({id(i): i for i in stored}.values())
    for item in unique:
        session.refresh(item)
    return [stock_svc.to_read(i) for i in unique]
