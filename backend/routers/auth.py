"""Authentication endpoints: signup and PIN login with lockout protection."""

import math
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from constants import LOCKOUT_MINUTES, MAX_FAILED_LOGIN_ATTEMPTS
from deps import get_db
from models import Profile, User
from schemas import AuthResponse, LoginRequest, SignupRequest, UserSummary
from security import create_token, hash_pin, run_dummy_pin_check, verify_pin

router = APIRouter(prefix="/auth", tags=["auth"])


def _find_user_by_phone(db: Session, normalized_phone: str) -> Optional[User]:
    # Strip spaces in SQL as well so space-formatted seed phones (+91 90000 000xx) still match.
    return db.scalar(
        select(User).where(
            or_(
                User.phone == normalized_phone,
                func.replace(User.phone, " ", "") == normalized_phone,
            )
        )
    )


@router.post("/signup", status_code=201, response_model=AuthResponse)
def signup(body: SignupRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Create a student account (and optional profile in one transaction) and issue a JWT."""
    if _find_user_by_phone(db, body.phone) is not None:
        raise HTTPException(
            status_code=409,
            detail="An account with this phone already exists",
        )

    user = User(
        name=body.name,
        phone=body.phone,
        pin_hash=hash_pin(body.pin),
        college=body.college,
        is_seed=False,
        failed_attempts=0,
        locked_until=None,
    )
    try:
        db.add(user)
        db.flush()

        if body.profile is not None:
            db.add(
                Profile(
                    user_id=user.id,
                    skills=body.profile.skills,
                    tools=body.profile.tools,
                    role_wanted=body.profile.role_wanted,
                    working_style=body.profile.working_style,
                    availability=body.profile.availability,
                    past_hackathons=body.profile.past_hackathons,
                    github_url=body.profile.github_url,
                    bio=body.profile.bio,
                )
            )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An account with this phone already exists",
        ) from exc

    return AuthResponse(
        access_token=create_token(user.id),
        user=UserSummary.model_validate(user),
    )


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    """Authenticate a student by normalized phone + PIN and enforce lockout after 5 failures."""
    now = datetime.now(timezone.utc)
    user = _find_user_by_phone(db, body.phone)

    if user is None:
        run_dummy_pin_check(body.pin)
        raise HTTPException(status_code=401, detail="Invalid phone or PIN")

    if user.locked_until is not None:
        locked_until = (
            user.locked_until
            if user.locked_until.tzinfo is not None
            else user.locked_until.replace(tzinfo=timezone.utc)
        )
        if locked_until > now:
            minutes_remaining = max(1, math.ceil((locked_until - now).total_seconds() / 60))
            raise HTTPException(
                status_code=423,
                detail=f"Account temporarily locked. Try again in {minutes_remaining} minute(s).",
            )
        # Reset an expired lockout window before checking the new attempt.
        user.failed_attempts = 0
        user.locked_until = None

    if not verify_pin(body.pin, user.pin_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
            user.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)
            db.commit()
            raise HTTPException(
                status_code=423,
                detail=f"Account temporarily locked. Try again in {LOCKOUT_MINUTES} minute(s).",
            )
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid phone or PIN")

    user.failed_attempts = 0
    user.locked_until = None
    db.commit()

    return AuthResponse(
        access_token=create_token(user.id),
        user=UserSummary.model_validate(user),
    )
