"""Remembered item names used for autocomplete suggestions."""

from __future__ import annotations

from datetime import datetime
from typing import ClassVar

from sqlmodel import Field, SQLModel


class SuggestionDB(SQLModel, table=True):
    __tablename__: ClassVar[str] = "suggestion"

    id: int | None = Field(default=None, primary_key=True)
    key: str = Field(index=True, unique=True, max_length=200)
    name: str = Field(max_length=200)
    category_id: int | None = None
    use_count: int = 1
    last_used: datetime


class SuggestionRead(SQLModel):
    id: int
    name: str
    category_id: int | None
    use_count: int
