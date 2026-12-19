"""Marker (per-item label such as "Angebot") models."""

from __future__ import annotations

from typing import ClassVar

from sqlmodel import Field, SQLModel

COLOR_PATTERN = r"^#[0-9a-fA-F]{6}$"


class MarkerBase(SQLModel):
    name: str = Field(min_length=1, max_length=50)
    short: str = Field(min_length=1, max_length=3)
    color: str = Field(default="#f59e0b", schema_extra={"pattern": COLOR_PATTERN})
    sort_order: int = 0


class MarkerDB(MarkerBase, table=True):
    __tablename__: ClassVar[str] = "marker"

    id: int | None = Field(default=None, primary_key=True)


class ItemMarkerLink(SQLModel, table=True):
    __tablename__: ClassVar[str] = "item_marker"

    item_id: int = Field(primary_key=True)
    marker_id: int = Field(primary_key=True)


class MarkerCreate(MarkerBase):
    pass


class MarkerUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=50)
    short: str | None = Field(default=None, min_length=1, max_length=3)
    color: str | None = Field(default=None, schema_extra={"pattern": COLOR_PATTERN})
    sort_order: int | None = None


class MarkerRead(MarkerBase):
    id: int
