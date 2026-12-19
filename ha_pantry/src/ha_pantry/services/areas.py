"""Business logic for storage areas."""

from __future__ import annotations

from sqlmodel import Session, col, select

from ..models.area import AreaCreate, AreaDB, AreaReorderItem, AreaUpdate
from ..models.stock import StockDB


class AreaNotEmptyError(Exception):
    pass


def list_areas(session: Session) -> list[AreaDB]:
    return list(session.exec(select(AreaDB).order_by(col(AreaDB.sort_order), col(AreaDB.id))).all())


def create_area(session: Session, data: AreaCreate) -> AreaDB:
    area = AreaDB.model_validate(data)
    session.add(area)
    session.commit()
    session.refresh(area)
    return area


def update_area(session: Session, area_id: int, data: AreaUpdate) -> AreaDB | None:
    area = session.get(AreaDB, area_id)
    if area is None:
        return None
    area.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(area)
    session.commit()
    session.refresh(area)
    return area


def delete_area(session: Session, area_id: int) -> bool:
    area = session.get(AreaDB, area_id)
    if area is None:
        return False
    if session.exec(select(StockDB).where(StockDB.area_id == area_id)).first() is not None:
        raise AreaNotEmptyError
    session.delete(area)
    session.commit()
    return True


def reorder_areas(session: Session, items: list[AreaReorderItem]) -> None:
    for item in items:
        area = session.get(AreaDB, item.id)
        if area is not None:
            area.sort_order = item.sort_order
            session.add(area)
    session.commit()
