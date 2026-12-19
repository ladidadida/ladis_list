"""Shapes of Shopping List add-on data as seen by the pantry."""

from __future__ import annotations

from sqlmodel import SQLModel


class ShoppingStatus(SQLModel):
    available: bool
    url: str


class ShoppingListRef(SQLModel):
    id: int
    name: str


class ShoppingItemRef(SQLModel):
    id: int
    name: str
    quantity: str | None = None
    checked: bool = False
    list_id: int | None = None


class ShoppingAddResult(SQLModel):
    added: bool
    item: ShoppingItemRef


class Suggestion(SQLModel):
    name: str
    source: str
