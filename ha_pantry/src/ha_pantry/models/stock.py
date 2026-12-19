"""Stock item models."""

from __future__ import annotations

from datetime import date, datetime
from typing import ClassVar

from sqlmodel import Field, SQLModel


class StockBase(SQLModel):
    name: str = Field(min_length=1, max_length=200)
    area_id: int
    quantity: float = Field(default=1, ge=0)
    unit: str | None = Field(default=None, max_length=30)
    best_before: date | None = None
    frozen_on: date | None = None
    min_quantity: float | None = Field(default=None, ge=0)
    note: str | None = Field(default=None, max_length=500)


class StockDB(StockBase, table=True):
    __tablename__: ClassVar[str] = "stock_item"

    id: int | None = Field(default=None, primary_key=True)
    updated_at: datetime


class StockCreate(StockBase):
    pass


class StockUpdate(SQLModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    area_id: int | None = None
    quantity: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=30)
    best_before: date | None = None
    frozen_on: date | None = None
    min_quantity: float | None = Field(default=None, ge=0)
    note: str | None = Field(default=None, max_length=500)


class StockAdjust(SQLModel):
    delta: float


class StockRead(StockBase):
    id: int
    updated_at: datetime
    needs_restock: bool = False


class ToShoppingRequest(SQLModel):
    list_id: int | None = None
    quantity: str | None = Field(default=None, max_length=50)


class PutAwayEntry(SQLModel):
    shopping_item_id: int | None = None
    name: str = Field(min_length=1, max_length=200)
    area_id: int
    quantity: float = Field(default=1, gt=0)
    unit: str | None = Field(default=None, max_length=30)
    best_before: date | None = None
    frozen_on: date | None = None


class PutAwayRequest(SQLModel):
    entries: list[PutAwayEntry] = Field(min_length=1, max_length=200)


class PutAwayResult(SQLModel):
    stored: list[StockRead]
    removed_from_list: int
    list_errors: int
