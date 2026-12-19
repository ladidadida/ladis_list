"""Business logic for stock items."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from sqlmodel import Session, col, select

from ..models.area import AreaDB
from ..models.stock import PutAwayEntry, StockAdjust, StockCreate, StockDB, StockRead, StockUpdate


class UnknownAreaError(Exception):
    pass


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def to_read(item: StockDB) -> StockRead:
    needs = item.min_quantity is not None and item.quantity < item.min_quantity
    return StockRead.model_validate(item, update={"needs_restock": needs})


def _check_area(session: Session, area_id: int) -> None:
    if session.get(AreaDB, area_id) is None:
        raise UnknownAreaError


def list_stock(
    session: Session,
    area_id: int | None = None,
    expiring_within_days: int | None = None,
    needs_restock: bool | None = None,
    today: date | None = None,
) -> list[StockRead]:
    stmt = select(StockDB).order_by(col(StockDB.name))
    if area_id is not None:
        stmt = stmt.where(StockDB.area_id == area_id)
    if expiring_within_days is not None:
        limit = (today or date.today()) + timedelta(days=expiring_within_days)
        stmt = stmt.where(col(StockDB.best_before).is_not(None), col(StockDB.best_before) <= limit)
        stmt = stmt.where(col(StockDB.quantity) > 0)
    items = [to_read(i) for i in session.exec(stmt).all()]
    if needs_restock is not None:
        items = [i for i in items if i.needs_restock == needs_restock]
    return items


def get_stock(session: Session, item_id: int) -> StockDB | None:
    return session.get(StockDB, item_id)


def create_stock(session: Session, data: StockCreate) -> StockRead:
    _check_area(session, data.area_id)
    item = StockDB.model_validate(data, update={"updated_at": _now()})
    session.add(item)
    session.commit()
    session.refresh(item)
    return to_read(item)


def update_stock(session: Session, item_id: int, data: StockUpdate) -> StockRead | None:
    item = session.get(StockDB, item_id)
    if item is None:
        return None
    patch = data.model_dump(exclude_unset=True)
    if patch.get("area_id") is not None:
        _check_area(session, patch["area_id"])
    elif "area_id" in patch:
        del patch["area_id"]
    item.sqlmodel_update(patch)
    item.updated_at = _now()
    session.add(item)
    session.commit()
    session.refresh(item)
    return to_read(item)


def adjust_stock(session: Session, item_id: int, data: StockAdjust) -> StockRead | None:
    item = session.get(StockDB, item_id)
    if item is None:
        return None
    item.quantity = max(item.quantity + data.delta, 0)
    item.updated_at = _now()
    session.add(item)
    session.commit()
    session.refresh(item)
    return to_read(item)


def delete_stock(session: Session, item_id: int) -> bool:
    item = session.get(StockDB, item_id)
    if item is None:
        return False
    session.delete(item)
    session.commit()
    return True


def store(session: Session, entry: PutAwayEntry | StockCreate) -> StockDB:
    """Add to a matching entry (same name, area, unit and dates) or create a new one.

    Caller commits.
    """
    _check_area(session, entry.area_id)
    candidates = session.exec(
        select(StockDB).where(
            StockDB.area_id == entry.area_id,
            StockDB.best_before == entry.best_before,
            StockDB.frozen_on == entry.frozen_on,
        )
    ).all()
    key = entry.name.strip().casefold()
    unit = (entry.unit or "").casefold()
    for item in candidates:
        if item.name.strip().casefold() == key and (item.unit or "").casefold() == unit:
            item.quantity += entry.quantity
            item.updated_at = _now()
            session.add(item)
            return item
    item = StockDB(
        name=entry.name.strip(),
        area_id=entry.area_id,
        quantity=entry.quantity,
        unit=entry.unit,
        best_before=entry.best_before,
        frozen_on=entry.frozen_on,
        updated_at=_now(),
    )
    session.add(item)
    return item


def names_matching(session: Session, query: str, limit: int) -> list[str]:
    q = query.strip().casefold()
    seen: dict[str, str] = {}
    for name in session.exec(select(StockDB.name).order_by(col(StockDB.updated_at).desc())).all():
        key = name.casefold()
        if q in key and key not in seen:
            seen[key] = name
    ordered = sorted(seen.values(), key=lambda n: (not n.casefold().startswith(q), n.casefold()))
    return ordered[:limit]
