"""Turn pasted text or CSV into an editable import preview."""

from __future__ import annotations

from sqlmodel import Session

from ..models.importer import ImportPreviewRequest, ImportRow
from . import categories, markers, suggestions
from .parsing import parse_csv, parse_text


def preview(session: Session, request: ImportPreviewRequest) -> list[ImportRow]:
    parsed = parse_csv(request.content) if request.format == "csv" else parse_text(request.content)
    category_ids = {c.name.casefold(): c.id for c in categories.list_categories(session)}
    marker_table = markers.lookup(session)

    rows: list[ImportRow] = []
    for row in parsed:
        marker_ids, unknown = markers.resolve_tokens(row.marker_tokens, marker_table)
        name = " ".join([row.name, *(f"({t})" for t in unknown)])

        category_id: int | None = None
        unknown_category: str | None = None
        if row.category:
            category_id = category_ids.get(row.category.casefold())
            if category_id is None:
                unknown_category = row.category
        if category_id is None:
            known = suggestions.find(session, row.name)
            category_id = known.category_id if known else None

        rows.append(
            ImportRow(
                name=name[:200],
                quantity=row.quantity,
                category_id=category_id,
                marker_ids=marker_ids,
                unknown_category=unknown_category,
            )
        )
    return rows
