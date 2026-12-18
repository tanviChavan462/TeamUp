"""Greedy scarcity-ordered team suggestion using Ikigai sweet_spot scoring."""

from collections import defaultdict
from typing import Any

from sqlalchemy.orm import Session

from matching.filters import eligible_candidates
from matching.ikigai import compute_role_scarcity, score_ikigai
from matching.scoring import role_fit
from models import Hackathon, HackathonRole, User


def _meets_quality_bar(components: dict[str, Any]) -> bool:
    return not (components["skill_overlap"] == 0 and components["role_preference"] == 0)


def best_role_for_user(
    user: User,
    hackathon: Hackathon,
    roles: list[HackathonRole],
    *,
    scarcity_by_role: dict[int, float] | None = None,
    team_working_styles: list[str] | tuple[str, ...] = (),
) -> tuple[HackathonRole, dict[str, Any]]:
    """Select the highest sweet_spot role for a user, breaking ties deterministically."""
    scarcity_map = scarcity_by_role or {}
    best_role = roles[0]
    best_ikigai = score_ikigai(
        user,
        best_role,
        hackathon,
        role_scarcity=scarcity_map.get(best_role.id, 1.0),
        unfilled=True,
        team_working_styles=team_working_styles,
    )
    best_key = (
        best_ikigai["sweet_spot_raw"],
        best_ikigai["good_at_components"]["skill_overlap"],
        best_ikigai["good_at_components"]["role_preference"],
        -best_role.id,
    )

    for role in roles[1:]:
        ikigai = score_ikigai(
            user,
            role,
            hackathon,
            role_scarcity=scarcity_map.get(role.id, 1.0),
            unfilled=True,
            team_working_styles=team_working_styles,
        )
        key = (
            ikigai["sweet_spot_raw"],
            ikigai["good_at_components"]["skill_overlap"],
            ikigai["good_at_components"]["role_preference"],
            -role.id,
        )
        if key > best_key:
            best_role = role
            best_ikigai = ikigai
            best_key = key

    return best_role, best_ikigai


def suggest_team(db: Session, hackathon: Hackathon, requester: User) -> dict[str, Any]:
    """Build a deterministic team around the requester using Ikigai sweet_spot + scarcity."""
    roles = sorted(hackathon.roles, key=lambda r: r.id)
    candidates, _excluded = eligible_candidates(db, hackathon, requester)

    scarcity_by_role: dict[int, float] = {
        role.id: compute_role_scarcity(role, candidates) for role in roles
    }

    filled_counts: dict[int, int] = defaultdict(int)
    used_user_ids: set[int] = set()
    members: list[dict[str, Any]] = []

    # Step 1: Place the requester first in the role that fits their Ikigai sweet spot best.
    if roles and hackathon.team_size_max >= 1:
        req_role, req_ikigai = best_role_for_user(
            requester,
            hackathon,
            roles,
            scarcity_by_role=scarcity_by_role,
            team_working_styles=(),
        )
        members.append(
            {
                "user": requester,
                "is_requester": True,
                "role": req_role,
                "score": req_ikigai["sweet_spot_raw"],
                "sweet_spot": req_ikigai["sweet_spot"],
                "circles": req_ikigai["circles"],
                "discover_pending": req_ikigai["discover_pending"],
                "matched_love_keywords": req_ikigai["matched_love_keywords"],
                "components": req_ikigai["good_at_components"],
                "reason": req_ikigai["reason"],
            }
        )
        filled_counts[req_role.id] += 1
        used_user_ids.add(requester.id)

    # Precompute static Good At components for quality-bar checks across candidate/role pairs.
    good_at_by_pair: dict[tuple[int, int], dict[str, Any]] = {
        (cand.id, role.id): role_fit(cand.profile, role)["components"]
        for cand in candidates
        for role in roles
    }

    exhausted_role_ids: set[int] = set()

    # Step 2: Fill remaining slots greedily by role scarcity using Ikigai sweet_spot.
    while len(members) < hackathon.team_size_max:
        team_styles = [
            m["user"].profile.working_style
            for m in members
            if m["user"].profile and m["user"].profile.working_style
        ]
        scarcest_choice = None

        for role in roles:
            if role.id in exhausted_role_ids:
                continue
            if filled_counts[role.id] >= role.count_needed:
                continue

            qualifying_cands = [
                cand
                for cand in candidates
                if cand.id not in used_user_ids
                and _meets_quality_bar(good_at_by_pair[(cand.id, role.id)])
            ]
            if not qualifying_cands:
                exhausted_role_ids.add(role.id)
                continue

            scarcity_key = (len(qualifying_cands), role.id)
            if scarcest_choice is None or scarcity_key < scarcest_choice[0]:
                scarcest_choice = (scarcity_key, role, qualifying_cands)

        if scarcest_choice is None:
            break

        _, chosen_role, qualifying_cands = scarcest_choice
        scored_qualifying = [
            (
                cand,
                score_ikigai(
                    cand,
                    chosen_role,
                    hackathon,
                    role_scarcity=scarcity_by_role[chosen_role.id],
                    unfilled=True,
                    team_working_styles=team_styles,
                ),
            )
            for cand in qualifying_cands
        ]

        # Tie-breaker: higher sweet_spot -> higher skill_overlap -> lower user id.
        chosen_cand, chosen_ikigai = min(
            scored_qualifying,
            key=lambda pair: (
                -pair[1]["sweet_spot_raw"],
                -pair[1]["good_at_components"]["skill_overlap"],
                pair[0].id,
            ),
        )

        members.append(
            {
                "user": chosen_cand,
                "is_requester": False,
                "role": chosen_role,
                "score": chosen_ikigai["sweet_spot_raw"],
                "sweet_spot": chosen_ikigai["sweet_spot"],
                "circles": chosen_ikigai["circles"],
                "discover_pending": chosen_ikigai["discover_pending"],
                "matched_love_keywords": chosen_ikigai["matched_love_keywords"],
                "components": chosen_ikigai["good_at_components"],
                "reason": chosen_ikigai["reason"],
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
