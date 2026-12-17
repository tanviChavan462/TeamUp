"""Authenticated profile endpoints for the current user."""

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from deps import get_current_user, get_db
from models import Profile, User
from schemas import ProfileResponse, ProfileUpsert

router = APIRouter(prefix="/profile", tags=["profile"])


def _to_profile_response(user: User, profile: Optional[Profile]) -> ProfileResponse:
    if profile is None:
        return ProfileResponse(
            user_id=user.id,
            name=user.name,
            college=user.college,
            skills=[],
            tools=[],
            past_hackathons=0,
        )
    return ProfileResponse(
        user_id=user.id,
        name=user.name,
        college=user.college,
        skills=profile.skills,
        tools=profile.tools,
        role_wanted=profile.role_wanted,
        working_style=profile.working_style,
        availability=profile.availability,
        past_hackathons=profile.past_hackathons,
        github_url=profile.github_url,
        bio=profile.bio,
    )


@router.get("/me", response_model=ProfileResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Return the caller's profile or an empty-but-valid placeholder object."""
    profile = db.get(Profile, current_user.id)
    return _to_profile_response(current_user, profile)


@router.put("/me", response_model=ProfileResponse)
def upsert_my_profile(
    body: ProfileUpsert,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Create or update only the authenticated caller's profile."""
    profile = db.get(Profile, current_user.id)
    if profile is None:
        profile = Profile(user_id=current_user.id)
        db.add(profile)

    profile.skills = body.skills
    profile.tools = body.tools
    profile.role_wanted = body.role_wanted
    profile.working_style = body.working_style
    profile.availability = body.availability
    profile.past_hackathons = body.past_hackathons
    profile.github_url = body.github_url
    profile.bio = body.bio

    db.commit()
    db.refresh(profile)
    return _to_profile_response(current_user, profile)
