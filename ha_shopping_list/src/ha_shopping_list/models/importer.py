"""Request/response schemas for the list importer."""

from __future__ import annotations

from typing import Literal

from sqlmodel import Field, SQLModel


class ImportPreviewRequest(SQLModel):
    format: Literal["text", "csv"]
    content: str = Field(max_length=500_000)


class ImportRow(SQLModel):
    name: str
    quantity: str | None = None
    category_id: int | None = None
    marker_ids: list[int] = Field(default_factory=list)
    unknown_category: str | None = None
