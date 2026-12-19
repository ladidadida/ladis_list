"""API router for /api/v1/areas."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from ..database import get_session
from ..models.area import AreaCreate, AreaRead, AreaReorderItem, AreaUpdate
from ..services import areas as svc

router = APIRouter(prefix="/areas", tags=["areas"])


@router.get("", response_model=list[AreaRead])
def get_areas(session: Session = Depends(get_session)) -> list[AreaRead]:
    return svc.list_areas(session)  # type: ignore[return-value]


@router.post("", response_model=AreaRead, status_code=201)
def post_area(data: AreaCreate, session: Session = Depends(get_session)) -> AreaRead:
    return svc.create_area(session, data)  # type: ignore[return-value]


@router.patch("/reorder", status_code=204)
def patch_reorder(data: list[AreaReorderItem], session: Session = Depends(get_session)) -> None:
    svc.reorder_areas(session, data)


@router.patch("/{area_id}", response_model=AreaRead)
def patch_area(area_id: int, data: AreaUpdate, session: Session = Depends(get_session)) -> AreaRead:
    area = svc.update_area(session, area_id, data)
    if area is None:
        raise HTTPException(status_code=404, detail="Area not found")
    return area  # type: ignore[return-value]


@router.delete("/{area_id}", status_code=204)
def delete_area(area_id: int, session: Session = Depends(get_session)) -> None:
    try:
        deleted = svc.delete_area(session, area_id)
    except svc.AreaNotEmptyError:
        raise HTTPException(status_code=422, detail="Area still contains items") from None
    if not deleted:
        raise HTTPException(status_code=404, detail="Area not found")
