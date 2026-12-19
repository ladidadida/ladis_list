"""API router for /api/v1/suggestions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from ..database import get_session
from ..models.suggestion import SuggestionRead
from ..services import suggestions as svc

router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.get("", response_model=list[SuggestionRead])
def get_suggestions(
    q: str = Query(default="", max_length=200),
    limit: int = Query(default=8, ge=1, le=50),
    session: Session = Depends(get_session),
) -> list[SuggestionRead]:
    return svc.search(session, q, limit)  # type: ignore[return-value]


@router.delete("/{suggestion_id}", status_code=204)
def delete_suggestion(suggestion_id: int, session: Session = Depends(get_session)) -> None:
    if not svc.delete_suggestion(session, suggestion_id):
        raise HTTPException(status_code=404, detail="Suggestion not found")
