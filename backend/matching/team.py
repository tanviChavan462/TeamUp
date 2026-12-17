"""Greedy scarcity-ordered team suggestion algorithm."""

from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session

from matching.filters import eligible_candidates
from matching.scoring import explain, role_fit
from models import Hackathon, HackathonRole, User


def _meets_quality_bar(fit: dict[str, Any]) -> bool:
    comp = fit["components"]
    return not (comp["skill_overlap"] == 0 and comp["role_preference"] == 0)


def _best_role_for_user(
    user: User, roles: list[HackathonRole]
) -> tuple[HackathonRole, dict[str, Any]]:
    """Select the highest-scoring role for a user, breaking ties deterministically."""
    best_role = roles[0]
    best_fit = role_fit(user.profile, best_role)
    best_key = (
        best_fit["total"],
        best_fit["components"]["skill_overlap"],
        best_fit["components"]["role_preference"],
        -best_role.id,
    )

    for role in roles[1:]:
        fit = role_fit(user.profile, role)
        key = (
            fit["total"],
            fit["components"]["skill_overlap"],
            fit["components"]["role_preference"],
            -role.id,
        )
        if key > best_key:
            best_role = role
            best_fit = fit
            best_key = key

    return best_role, best_fit


def suggest_team(db: Session, hackathon: Hackathon, requester: User) -> dict[str, Any]:
    """Build a deterministic team around the requester using scarcity-first role filling."""
    roles = sorted(hackathon.roles, key=lambda r: r.id)
    candidates, _excluded = eligible_candidates(db, hackathon, requester)

    filled_counts: dict[int, int] = defaultdict(int)
    used_user_ids: set[int] = set()
    members: list[dict[str, Any]] = []

    # Step 1: Place the requester first in the role that fits them best.
    if roles and hackathon.team_size_max >= 1:
        req_role, req_fit = _best_role_for_user(requester, roles)
        members.append(
            {
                "user": requester,
                "is_requester": True,
                "role": req_role,
                "score": req_fit["total"],
                "components": req_fit["components"],
                "reason": explain(requester, req_role, req_fit["components"]),
            }
        )
        filled_counts[req_role.id] += 1
        used_user_ids.add(requester.id)

    # Precompute fits for all eligible candidates across all roles once.
    fits_by_pair: dict[tuple[int, int], dict[str, Any]] = {
        (cand.id, role.id): role_fit(cand.profile, role)
        for cand in candidates
        for role in roles
    }

    exhausted_role_ids: set[int] = set()

    # Step 2: Fill remaining slots greedily, starting with the scarcest role first.
    while len(members) < hackathon.team_size_max:
        scarcest_choice = None

        for role in roles:
            if role.id in exhausted_role_ids:
                continue
            if filled_counts[role.id] >= role.count_needed:
                continue

            qualifying = [
                (cand, fits_by_pair[(cand.id, role.id)])
                for cand in candidates
                if cand.id not in used_user_ids
                and _meets_quality_bar(fits_by_pair[(cand.id, role.id)])
            ]
            if not qualifying:
                exhausted_role_ids.add(role.id)
                continue

            scarcity_key = (len(qualifying), role.id)
            if scarcest_choice is None or scarcity_key < scarcest_choice[0]:
                scarcest_choice = (scarcity_key, role, qualifying)

        if scarcest_choice is None:
            break

        _, chosen_role, qualifying = scarcest_choice
        # Break candidate ties deterministically: higher total -> higher skill_overlap -> lower user id.
        chosen_cand, chosen_fit = min(
            qualifying,
            key=lambda pair: (
                -pair[1]["total"],
                -pair[1]["components"]["skill_overlap"],
                pair[0].id,
            ),
        )

        members.append(
            {
                "user": chosen_cand,
                "is_requester": False,
                "role": chosen_role,
                "score": chosen_fit["total"],
                "components": chosen_fit["components"],
                "reason": explain(chosen_cand, chosen_role, chosen_fit["components"]),
            }
        )
        filled_counts[chosen_role.id] += 1
        used_user_ids.add(chosen_cand.id)

    # Step 3: Collect uncovered roles and coverage stats.
    uncovered_roles: list[dict[str, Any]] = []
    roles_needed_total = sum(role.count_needed for role in roles)
    roles_covered_total = sum(filled_counts[role.id] for role in roles)

    cap_reached = len(members) >= hackathon.team_size_max
    for role in roles:
        filled = filled_counts[role.id]
        if filled < role.count_needed:
            if cap_reached and role.id not in exhausted_role_ids:
                gap_reason = f"Team size cap ({hackathon.team_size_max}) reached"
            else:
                gap_reason = f"No good match yet for {role.role_name}"
            uncovered_roles.append(
                {
                    "role": role,
                    "needed": role.count_needed,
                    "filled": filled,
                    "reason": gap_reason,
                }
            )

    coverage_percent = (
        round((roles_covered_total / roles_needed_total) * 100)
        if roles_needed_total > 0
        else 100
    )

    team_size = len(members)
    warning = (
        f"Team has {team_size} member(s), below the minimum team size of {hackathon.team_size_min}."
        if team_size < hackathon.team_size_min
        else None
    )

    return {
        "hackathon_id": hackathon.id,
        "hackathon_name": hackathon.name,
        "members": members,
        "uncovered_roles": uncovered_roles,
        "roles_needed_total": roles_needed_total,
        "roles_covered_total": roles_covered_total,
        "coverage_percent": coverage_percent,
        "team_size": team_size,
        "team_size_min": hackathon.team_size_min,
        "team_size_max": hackathon.team_size_max,
        "warning": warning,
    }
