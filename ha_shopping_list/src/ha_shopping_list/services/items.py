"""Business logic for item operations."""

from __future__ import annotations

from sqlmodel import Session, select

from ..models.item import ItemBulkCreate, ItemCreate, ItemDB, ItemRead, ItemUpdate
from . import markers, suggestions
from .parsing import split_trailing_tags


def _to_read(session: Session, items: list[ItemDB]) -> list[ItemRead]:
    links = markers.marker_ids_for(session, [i.id for i in items if i.id is not None])
    return [
        ItemRead.model_validate(item, update={"marker_ids": links.get(item.id or -1, [])})
        for item in items
    ]


def _extract_tags(name: str, table: dict[str, int]) -> tuple[str, list[int]]:
    """Turn trailing "(A)" codes of known markers into marker ids."""
    clean, tags = split_trailing_tags(name)
    ids, unknown = markers.resolve_tokens(tags, table)
    if not ids or not clean:
        return name.strip(), []
    return " ".join([clean, *(f"({t})" for t in unknown)]), ids


def list_items(
    session: Session, checked: bool | None = None, list_id: int | None = None
) -> list[ItemRead]:
    stmt = select(ItemDB)
    if checked is not None:
        stmt = stmt.where(ItemDB.checked == checked)  # noqa: E712
    if list_id is not None:
        stmt = stmt.where(ItemDB.list_id == list_id)
    return _to_read(session, list(session.exec(stmt).all()))


def _add_item(session: Session, data: ItemCreate, table: dict[str, int]) -> ItemDB:
    name, tag_ids = _extract_tags(data.name, table)
    category_id = data.category_id
    if "category_id" not in data.model_fields_set:
        known = suggestions.find(session, name)
        category_id = known.category_id if known else None
    item = ItemDB(name=name, quantity=data.quantity, category_id=category_id, list_id=data.list_id)
    session.add(item)
    session.flush()
    assert item.id is not None
    markers.set_item_markers(session, item.id, [*data.marker_ids, *tag_ids])
    suggestions.remember(session, name, category_id)
    return item


def create_item(session: Session, data: ItemCreate) -> ItemRead:
    item = _add_item(session, data, markers.lookup(session))
    session.commit()
    session.refresh(item)
    suggestions.prune(session)
    return _to_read(session, [item])[0]


def create_items_bulk(session: Session, data: ItemBulkCreate) -> list[ItemRead]:
    table = markers.lookup(session)
    created: list[ItemDB] = []
    for entry in data.items:
        if entry.list_id is None:
            entry = entry.model_copy(update={"list_id": data.list_id})
        created.append(_add_item(session, entry, table))
    session.commit()
    for item in created:
        session.refresh(item)
    suggestions.prune(session)
    return _to_read(session, created)


def update_item(session: Session, item_id: int, data: ItemUpdate) -> ItemRead | None:
    item = session.get(ItemDB, item_id)
    if item is None:
        return None
    patch = data.model_dump(exclude_unset=True, exclude={"marker_ids"})
    tag_ids: list[int] = []
    if "name" in patch:
        patch["name"], tag_ids = _extract_tags(patch["name"], markers.lookup(session))
    item.sqlmodel_update(patch)
    session.add(item)

    if data.marker_ids is not None or tag_ids:
        current = markers.marker_ids_for(session, [item_id]).get(item_id, [])
        base = data.marker_ids if data.marker_ids is not None else current
        markers.set_item_markers(session, item_id, [*base, *tag_ids])
    if "name" in patch or "category_id" in patch:
        suggestions.remember(session, item.name, item.category_id, count_use=False)

    session.commit()
    session.refresh(item)
    return _to_read(session, [item])[0]


def delete_item(session: Session, item_id: int) -> bool:
    item = session.get(ItemDB, item_id)
    if item is None:
        return False
    markers.remove_item_links(session, [item_id])
    session.delete(item)
    session.commit()
    return True


def delete_checked_items(session: Session, list_id: int | None = None) -> int:
    stmt = select(ItemDB).where(ItemDB.checked == True)  # noqa: E712
    if list_id is not None:
        stmt = stmt.where(ItemDB.list_id == list_id)
    items = list(session.exec(stmt).all())
    markers.remove_item_links(session, [i.id for i in items if i.id is not None])
    for item in items:
        session.delete(item)
    session.commit()
    return len(items)


def convert_name_tags(session: Session) -> int:
    """Turn trailing marker codes in existing item names into marker links."""
    table = markers.lookup(session)
    if not table:
        return 0
    changed = 0
    for item in session.exec(select(ItemDB)).all():
        assert item.id is not None
        name, tag_ids = _extract_tags(item.name, table)
        if not tag_ids:
            continue
        current = markers.marker_ids_for(session, [item.id]).get(item.id, [])
        markers.set_item_markers(session, item.id, [*current, *tag_ids])
        item.name = name
        session.add(item)
        changed += 1
    session.commit()
    return changed
