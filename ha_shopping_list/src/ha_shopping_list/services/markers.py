"""Business logic for markers and item/marker links."""

from __future__ import annotations

from collections import defaultdict

from sqlmodel import Session, col, delete, select

from ..models.marker import ItemMarkerLink, MarkerCreate, MarkerDB, MarkerUpdate


def list_markers(session: Session) -> list[MarkerDB]:
    stmt = select(MarkerDB).order_by(col(MarkerDB.sort_order), col(MarkerDB.id))
    return list(session.exec(stmt).all())


def create_marker(session: Session, data: MarkerCreate) -> MarkerDB:
    marker = MarkerDB.model_validate(data)
    session.add(marker)
    session.commit()
    session.refresh(marker)
    return marker


def update_marker(session: Session, marker_id: int, data: MarkerUpdate) -> MarkerDB | None:
    marker = session.get(MarkerDB, marker_id)
    if marker is None:
        return None
    marker.sqlmodel_update(data.model_dump(exclude_unset=True))
    session.add(marker)
    session.commit()
    session.refresh(marker)
    return marker


def delete_marker(session: Session, marker_id: int) -> bool:
    marker = session.get(MarkerDB, marker_id)
    if marker is None:
        return False
    session.exec(delete(ItemMarkerLink).where(col(ItemMarkerLink.marker_id) == marker_id))
    session.delete(marker)
    session.commit()
    return True


def lookup(session: Session) -> dict[str, int]:
    """Map casefolded short codes and names to marker ids."""
    result: dict[str, int] = {}
    for marker in list_markers(session):
        assert marker.id is not None
        result.setdefault(marker.name.casefold(), marker.id)
        result[marker.short.casefold()] = marker.id
    return result


def resolve_tokens(tokens: list[str], table: dict[str, int]) -> tuple[list[int], list[str]]:
    """Return (marker ids, unresolved tokens)."""
    ids: list[int] = []
    unknown: list[str] = []
    for token in tokens:
        marker_id = table.get(token.casefold())
        if marker_id is None:
            unknown.append(token)
        elif marker_id not in ids:
            ids.append(marker_id)
    return ids, unknown


def marker_ids_for(session: Session, item_ids: list[int]) -> dict[int, list[int]]:
    result: dict[int, list[int]] = defaultdict(list)
    if not item_ids:
        return result
    links = session.exec(
        select(ItemMarkerLink)
        .where(col(ItemMarkerLink.item_id).in_(item_ids))
        .order_by(col(ItemMarkerLink.marker_id))
    ).all()
    for link in links:
        result[link.item_id].append(link.marker_id)
    return result


def set_item_markers(session: Session, item_id: int, marker_ids: list[int]) -> None:
    """Replace an item's markers; unknown marker ids are ignored. Caller commits."""
    existing = set(session.exec(select(MarkerDB.id)).all())
    session.exec(delete(ItemMarkerLink).where(col(ItemMarkerLink.item_id) == item_id))
    for marker_id in dict.fromkeys(marker_ids):
        if marker_id in existing:
            session.add(ItemMarkerLink(item_id=item_id, marker_id=marker_id))


def remove_item_links(session: Session, item_ids: list[int]) -> None:
    if item_ids:
        session.exec(delete(ItemMarkerLink).where(col(ItemMarkerLink.item_id).in_(item_ids)))
