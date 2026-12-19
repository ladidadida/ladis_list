"""API router for /api/v1/markers."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..database import get_session
from ..models.marker import MarkerCreate, MarkerRead, MarkerUpdate
from ..services import markers as svc

router = APIRouter(prefix="/markers", tags=["markers"])


@router.get("", response_model=list[MarkerRead])
def get_markers(session: Session = Depends(get_session)) -> list[MarkerRead]:
    return svc.list_markers(session)  # type: ignore[return-value]


@router.post("", response_model=MarkerRead, status_code=201)
def post_marker(data: MarkerCreate, session: Session = Depends(get_session)) -> MarkerRead:
    return svc.create_marker(session, data)  # type: ignore[return-value]


@router.patch("/{marker_id}", response_model=MarkerRead)
def patch_marker(
    marker_id: int, data: MarkerUpdate, session: Session = Depends(get_session)
) -> MarkerRead:
    marker = svc.update_marker(session, marker_id, data)
    if marker is None:
        raise HTTPException(status_code=404, detail="Marker not found")
    return marker  # type: ignore[return-value]


@router.delete("/{marker_id}", status_code=204)
def delete_marker(marker_id: int, session: Session = Depends(get_session)) -> None:
    if not svc.delete_marker(session, marker_id):
        raise HTTPException(status_code=404, detail="Marker not found")
