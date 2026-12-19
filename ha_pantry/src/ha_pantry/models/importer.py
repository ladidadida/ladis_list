"""Request/response schemas for the stock importer."""

from __future__ import annotations

from datetime import date
from typing import Literal

from sqlmodel import Field, SQLModel

from .stock import StockCreate


class ImportPreviewRequest(SQLModel):
    format: Literal["text", "csv"]
    content: str = Field(max_length=500_000)
    default_area_id: int | None = None


class ImportRow(SQLModel):
    name: str
    quantity: float
    unit: str | None = None
    area_id: int | None = None
    unknown_area: str | None = None
    best_before: date | None = None
    frozen_on: date | None = None
    min_quantity: float | None = None
    note: str | None = None


class StockBulkCreate(SQLModel):
    items: list[StockCreate] = Field(min_length=1, max_length=500)
