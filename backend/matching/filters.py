"""Hard-rule eligibility filtering for hackathon teammate matching."""

from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from matching.config import COMMITTED_APPLICATION_STATUSES, COMMITTED_INVITE_STATUS
from models import Application, Hackathon, Invite, User


@dataclass(frozen=True)
class ExcludedCandidate:
    user: User
    reason: str


def _colleges_match(college_a: str | None, college_b: str | None) -> bool:
    return (college_a or "").strip().lower() == (college_b or "").strip().lower()


def _committed_user_ids_for_hackathon(db: Session, hackathon_id: int) -> set[int]:
    """Return user IDs who accepted an invite or reached team_formed+ status for this hackathon."""
    app_user_ids = set(
        db.scalars(
            select(Application.user_id).where(
                Application.hackathon_id == hackathon_id,
                Application.status.in_(COMMITTED_APPLICATION_STATUSES),
            )
        )
    )

    accepted_invites = db.execute(
        select(Invite.from_user_id, Invite.to_user_id).where(
            Invite.hackathon_id == hackathon_id,
            Invite.status == COMMITTED_INVITE_STATUS,
        )
    ).all()
    for from_id, to_id in accepted_invites:
        app_user_ids.add(from_id)
        app_user_ids.add(to_id)

    return app_user_ids


def check_requester_eligibility(
    db: Session, hackathon: Hackathon, requester: User
) -> tuple[bool, str]:
    """Check whether the requesting user is eligible to form a team for this hackathon."""
    if not hackathon.open_to_all_colleges and not _colleges_match(
        requester.college, hackathon.eligible_college
    ):
        return (
            False,
            f"This hackathon is restricted to {hackathon.eligible_college} students "
            f"(your account lists {requester.college}).",
        )

    committed_ids = _committed_user_ids_for_hackathon(db, hackathon.id)
    if requester.id in committed_ids:
        return (
            False,
            "You are already committed to a team for this hackathon.",
        )

    if hackathon.open_to_all_colleges:
        return (True, "You are eligible — this hackathon is open to all colleges.")
    return (
        True,
        f"You are eligible — open to {hackathon.eligible_college} students, matching your college.",
    )


def eligible_candidates(
    db: Session, hackathon: Hackathon, requester: User
) -> tuple[list[User], list[ExcludedCandidate]]:
    """Apply hard eligibility filters and return (eligible_users, excluded_with_reasons)."""
    users = list(
        db.scalars(
            select(User).options(selectinload(User.profile)).order_by(User.id.asc())
        )
    )
    committed_ids = _committed_user_ids_for_hackathon(db, hackathon.id)

    declined_ids = set(
        db.scalars(
            select(Invite.to_user_id).where(
                Invite.hackathon_id == hackathon.id,
                Invite.from_user_id == requester.id,
                Invite.status == "declined",
            )
        )
    )

    eligible: list[User] = []
    excluded: list[ExcludedCandidate] = []

    for user in users:
        if user.id == requester.id:
            excluded.append(ExcludedCandidate(user=user, reason="Current requester"))
            continue

        if not hackathon.open_to_all_colleges and not _colleges_match(
            user.college, hackathon.eligible_college
        ):
            excluded.append(
                ExcludedCandidate(
                    user=user,
                    reason=(
                        f"Restricted to {hackathon.eligible_college} "
                        f"(student is from {user.college})"
                    ),
                )
            )
            continue

        if user.id in committed_ids:
            excluded.append(
                ExcludedCandidate(
                    user=user,
                    reason="Already committed to a team for this hackathon",
                )
            )
            continue

        if user.id in declined_ids:
            excluded.append(
                ExcludedCandidate(
                    user=user,
                    reason="Declined an invite from you for this hackathon",
                )
            )
            continue

        if user.profile is None:
            excluded.append(
                ExcludedCandidate(user=user, reason="No profile completed yet")
            )
            continue

        eligible.append(user)

    return eligible, excluded
