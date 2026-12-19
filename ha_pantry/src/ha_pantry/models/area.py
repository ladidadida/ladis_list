"""Storage area (e.g. a freezer or a shelf) models."""

from __future__ import annotations

from typing import ClassVar

from sqlmodel import Field, SQLModel


class AreaBase(SQLModel):
    name: str = Field(min_length=1, max_length=100)
    is_freezer: bool = False
    sort_order: int = 0


class AreaDB(AreaBase, table=True):
    __tablename__: ClassVar[str] = "area"

    id: int | None = Field(default=None, primary_key=True)


class AreaCreate(AreaBase):
    pass


class AreaUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    is_freezer: bool | None = None
    sort_order: int | None = None


class AreaRead(AreaBase):
    id: int


class AreaReorderItem(SQLModel):
    id: int
    sort_order: int
