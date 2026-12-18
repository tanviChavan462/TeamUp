"""Authenticated teammate eligibility, candidate ranking, and Ikigai team suggestion endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from deps import get_current_user, get_db
from matching.config import DEFAULT_CANDIDATES_LIMIT, MAX_CANDIDATES_LIMIT
from matching.filters import check_requester_eligibility, eligible_candidates
from matching.ikigai import compute_role_scarcity, score_ikigai
from matching.normalize import normalize_skill
from matching.team import best_role_for_user, suggest_team
from models import Hackathon, HackathonRole, User
from schemas import (
    CandidateProfileSummary,
    EligibilityResponse,
    ExcludedCandidateOut,
    FitComponents,
    HackathonCandidatesResponse,
    IkigaiCircles,
    RankedCandidateOut,
    SuggestTeamResponse,
    TeamMemberOut,
    UncoveredRoleOut,
)

router = APIRouter(prefix="/hackathons", tags=["matching"])


def _get_hackathon_with_roles(db: Session, hackathon_id: int) -> Hackathon:
    hackathon = db.scalar(
        select(Hackathon)
        .options(selectinload(Hackathon.roles))
        .where(Hackathon.id == hackathon_id)
    )
    if hackathon is None:
        raise HTTPException(status_code=404, detail="Hackathon not found")
    return hackathon


def _to_candidate_summary(user: User) -> CandidateProfileSummary:
    profile = user.profile
    return CandidateProfileSummary(
        id=user.id,
        name=user.name,
        college=user.college,
        skills=list(profile.skills) if profile else [],
        tools=list(profile.tools) if profile else [],
        role_wanted=profile.role_wanted if profile else None,
        working_style=profile.working_style if profile else None,
        github_url=profile.github_url if profile else None,
        bio=profile.bio if profile else None,
    )


def _ensure_requester_eligible(
    db: Session, hackathon: Hackathon, requester: User
) -> None:
    eligible, reason = check_requester_eligibility(db, hackathon, requester)
    if not eligible:
        raise HTTPException(status_code=403, detail=reason)


def _resolve_role_filter(
    roles: list[HackathonRole], role_name: str
) -> HackathonRole:
    target = normalize_skill(role_name)
    for role in roles:
        if normalize_skill(role.role_name) == target:
            return role
    raise HTTPException(
        status_code=404,
        detail=f"Role '{role_name}' was not found for this hackathon",
    )


@router.get("/{hackathon_id}/eligibility", response_model=EligibilityResponse)
def get_my_eligibility(
    hackathon_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EligibilityResponse:
    """Report whether the current user is eligible for this hackathon and why."""
    hackathon = _get_hackathon_with_roles(db, hackathon_id)
    eligible, reason = check_requester_eligibility(db, hackathon, current_user)
    return EligibilityResponse(
        hackathon_id=hackathon.id,
        eligible=eligible,
        reason=reason,
    )


@router.get("/{hackathon_id}/candidates", response_model=HackathonCandidatesResponse)
def list_ranked_candidates(
    hackathon_id: int,
    role: Optional[str] = Query(default=None),
    limit: int = Query(default=DEFAULT_CANDIDATES_LIMIT, ge=1, le=MAX_CANDIDATES_LIMIT),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HackathonCandidatesResponse:
    """Rank eligible candidates by Ikigai sweet_spot for a role or their best-fitting role."""
    hackathon = _get_hackathon_with_roles(db, hackathon_id)
    _ensure_requester_eligible(db, hackathon, current_user)

    roles = sorted(hackathon.roles, key=lambda r: r.id)
    target_role = _resolve_role_filter(roles, role) if role and role.strip() else None

    candidates, excluded = eligible_candidates(db, hackathon, current_user)
    scarcity_by_role = {
        r.id: compute_role_scarcity(r, candidates) for r in roles
    }
    requester_styles = (
        [current_user.profile.working_style]
        if current_user.profile and current_user.profile.working_style
        else []
    )

    scored_rows: list[tuple[User, HackathonRole, dict]] = []
    if roles:
        for cand in candidates:
            if target_role is not None:
                chosen_role = target_role
                ikigai = score_ikigai(
                    cand,
                    chosen_role,
                    hackathon,
                    role_scarcity=scarcity_by_role[chosen_role.id],
                    unfilled=True,
                    team_working_styles=requester_styles,
                )
            else:
                chosen_role, ikigai = best_role_for_user(
                    cand,
                    hackathon,
                    roles,
                    scarcity_by_role=scarcity_by_role,
                    team_working_styles=requester_styles,
                )
            scored_rows.append((cand, chosen_role, ikigai))

    scored_rows.sort(
        key=lambda row: (
            -row[2]["sweet_spot_raw"],
            -row[2]["good_at_components"]["skill_overlap"],
            row[0].id,
        )
    )

    ranked_out = [
        RankedCandidateOut(
            user=_to_candidate_summary(cand),
            role_id=chosen_role.id,
            role_name=chosen_role.role_name,
            skills_needed=list(chosen_role.skills_needed),
            score=ikigai["sweet_spot_raw"],
            sweet_spot=ikigai["sweet_spot"],
            circles=IkigaiCircles(**ikigai["circles"]),
            discover_pending=ikigai["discover_pending"],
            matched_love_keywords=ikigai["matched_love_keywords"],
            components=FitComponents(**ikigai["good_at_components"]),
            reason=ikigai["reason"],
        )
        for cand, chosen_role, ikigai in scored_rows[:limit]
    ]

    excluded_out = [
        ExcludedCandidateOut(
            id=item.user.id,
            name=item.user.name,
            college=item.user.college,
            reason=item.reason,
        )
        for item in excluded
    ]

    return HackathonCandidatesResponse(
        hackathon_id=hackathon.id,
        role_filter=target_role.role_name if target_role else None,
        candidates=ranked_out,
        excluded=excluded_out,
    )


@router.get("/{hackathon_id}/suggest-team", response_model=SuggestTeamResponse)
def get_suggested_team(
    hackathon_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SuggestTeamResponse:
    """Suggest a deterministic Ikigai sweet-spot team covering this hackathon's roles."""
    hackathon = _get_hackathon_with_roles(db, hackathon_id)
    _ensure_requester_eligible(db, hackathon, current_user)

    result = suggest_team(db, hackathon, current_user)
    return SuggestTeamResponse(
        hackathon_id=result["hackathon_id"],
        hackathon_name=result["hackathon_name"],
        team_size=result["team_size"],
        team_size_min=result["team_size_min"],
        team_size_max=result["team_size_max"],
        roles_needed_total=result["roles_needed_total"],
        roles_covered_total=result["roles_covered_total"],
        coverage_percent=result["coverage_percent"],
        warning=result["warning"],
        members=[
            TeamMemberOut(
                user=_to_candidate_summary(member["user"]),
                is_requester=member["is_requester"],
                role_id=member["role"].id,
                role_name=member["role"].role_name,
                skills_needed=list(member["role"].skills_needed),
                score=member["score"],
                sweet_spot=member["sweet_spot"],
                circles=IkigaiCircles(**member["circles"]),
                discover_pending=member["discover_pending"],
                matched_love_keywords=member["matched_love_keywords"],
                components=FitComponents(**member["components"]),
                reason=member["reason"],
            )
            for member in result["members"]
        ],
        uncovered_roles=[
            UncoveredRoleOut(
                role_id=item["role"].id,
                role_name=item["role"].role_name,
                skills_needed=list(item["role"].skills_needed),
                needed=item["needed"],
                filled=item["filled"],
                reason=item["reason"],
            )
            for item in result["uncovered_roles"]
        ],
    )
