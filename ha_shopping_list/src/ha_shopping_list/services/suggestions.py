"""Remembering item names and ranking them as autocomplete suggestions."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta

from sqlmodel import Session, col, delete, func, select

from ..models.item import ItemDB
from ..models.suggestion import SuggestionDB
from .parsing import normalize_key

PRUNE_THRESHOLD = 500
PRUNE_MIN_AGE = timedelta(days=90)
RECENCY_HALF_LIFE_DAYS = 30.0


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def find(session: Session, name: str) -> SuggestionDB | None:
    key = normalize_key(name)
    return session.exec(select(SuggestionDB).where(SuggestionDB.key == key)).first()


def remember(
    session: Session,
    name: str,
    category_id: int | None,
    *,
    count_use: bool = True,
    now: datetime | None = None,
) -> None:
    """Record a use of ``name``; caller commits."""
    key = normalize_key(name)
    if not key:
        return
    now = now or _now()
    entry = find(session, name)
    if entry is None:
        entry = SuggestionDB(
            key=key, name=" ".join(name.split()), category_id=category_id, last_used=now
        )
    else:
        if category_id is not None:
            entry.category_id = category_id
        if count_use:
            entry.use_count += 1
            entry.last_used = now
        else:
            entry.name = " ".join(name.split())
    session.add(entry)


def prune(session: Session, now: datetime | None = None) -> int:
    """Drop one-off, stale entries once the table exceeds ``PRUNE_THRESHOLD``."""
    total = session.exec(select(func.count()).select_from(SuggestionDB)).one()
    if total <= PRUNE_THRESHOLD:
        return 0
    cutoff = (now or _now()) - PRUNE_MIN_AGE
    result = session.exec(
        delete(SuggestionDB).where(
            col(SuggestionDB.use_count) <= 1, col(SuggestionDB.last_used) < cutoff
        )
    )
    session.commit()
    return result.rowcount


def _score(entry: SuggestionDB, query: str, now: datetime) -> float:
    age_days = max((now - entry.last_used).total_seconds() / 86400, 0.0)
    recency = math.pow(0.5, age_days / RECENCY_HALF_LIFE_DAYS)
    score = math.log1p(entry.use_count) + 2 * recency
    if entry.key.startswith(query):
        score += 3
    elif any(word.startswith(query) for word in entry.key.split()):
        score += 1.5
    return score


def search(
    session: Session, query: str, limit: int = 8, now: datetime | None = None
) -> list[SuggestionDB]:
    key = normalize_key(query)
    stmt = select(SuggestionDB)
    if key:
        stmt = stmt.where(col(SuggestionDB.key).contains(key, autoescape=True))
    candidates = list(session.exec(stmt).all())
    now = now or _now()
    candidates.sort(key=lambda e: (-_score(e, key, now), e.key))
    return candidates[:limit]


def delete_suggestion(session: Session, suggestion_id: int) -> bool:
    entry = session.get(SuggestionDB, suggestion_id)
    if entry is None:
        return False
    session.delete(entry)
    session.commit()
    return True


def seed_from_items(session: Session) -> int:
    """Fill an empty suggestion table from the items currently on any list."""
    if session.exec(select(SuggestionDB)).first() is not None:
        return 0
    names = session.exec(select(ItemDB.name, ItemDB.category_id)).all()
    for name, category_id in names:
        remember(session, name, category_id)
        session.flush()
    session.commit()
    return len(names)
