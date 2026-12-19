"""API router for /api/v1/import."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlmodel import Session

from ..database import get_session
from ..models.importer import ImportPreviewRequest, ImportRow
from ..services import importer as svc

router = APIRouter(prefix="/import", tags=["import"])


@router.post("/preview", response_model=list[ImportRow])
def post_preview(
    data: ImportPreviewRequest, session: Session = Depends(get_session)
) -> list[ImportRow]:
    return svc.preview(session, data)
