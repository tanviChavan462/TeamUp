"""Public hackathon listing and detail endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from deps import get_db
from models import Hackathon, HackathonRole
from schemas import HackathonDetail, HackathonListItem

router = APIRouter(prefix="/hackathons", tags=["hackathons"])


@router.get("", response_model=list[HackathonListItem])
def list_hackathons(db: Session = Depends(get_db)) -> list[HackathonListItem]:
    """Return all hackathons sorted by upcoming deadline with their role counts."""
    stmt = (
        select(Hackathon, func.count(HackathonRole.id).label("roles_count"))
        .outerjoin(HackathonRole, HackathonRole.hackathon_id == Hackathon.id)
        .group_by(Hackathon.id)
        .order_by(Hackathon.deadline.asc())
    )
    rows = db.execute(stmt).all()
    return [
        HackathonListItem(
            id=hackathon.id,
            name=hackathon.name,
            deadline=hackathon.deadline,
            mode=hackathon.mode,
            location=hackathon.location,
            team_size_min=hackathon.team_size_min,
            team_size_max=hackathon.team_size_max,
            open_to_all_colleges=hackathon.open_to_all_colleges,
            eligible_college=hackathon.eligible_college,
            roles_count=roles_count,
        )
        for hackathon, roles_count in rows
    ]


@router.get("/{hackathon_id}", response_model=HackathonDetail)
def get_hackathon(hackathon_id: int, db: Session = Depends(get_db)) -> HackathonDetail:
    """Return full hackathon details and needed roles, or 404 when unknown."""
    stmt = (
        select(Hackathon)
        .options(selectinload(Hackathon.roles))
        .where(Hackathon.id == hackathon_id)
    )
    hackathon = db.scalar(stmt)
    if hackathon is None:
        raise HTTPException(status_code=404, detail="Hackathon not found")
    return HackathonDetail.model_validate(hackathon)
