"""Barcode → product mappings and scan results."""

from __future__ import annotations

from datetime import datetime
from typing import ClassVar, Literal

from sqlmodel import Field, SQLModel

from .stock import StockRead

CODE_MAX_LENGTH = 200


class BarcodeBase(SQLModel):
    name: str = Field(min_length=1, max_length=200)
    unit: str | None = Field(default=None, max_length=30)
    area_id: int | None = None


class BarcodeDB(BarcodeBase, table=True):
    __tablename__: ClassVar[str] = "barcode"

    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(index=True, unique=True, max_length=CODE_MAX_LENGTH)
    updated_at: datetime


class BarcodeSave(BarcodeBase):
    code: str = Field(min_length=1, max_length=CODE_MAX_LENGTH)


class BarcodeRead(BarcodeBase):
    id: int
    code: str
    updated_at: datetime


class ProductInfo(SQLModel):
    name: str
    brand: str | None = None
    package: str | None = None


class ScanResult(SQLModel):
    code: str
    name: str | None = None
    unit: str | None = None
    area_id: int | None = None
    source: Literal["local", "openfoodfacts"] | None = None
    brand: str | None = None
    package: str | None = None
    stock: list[StockRead] = Field(default_factory=list)
