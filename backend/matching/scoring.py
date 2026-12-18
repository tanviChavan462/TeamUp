"""Pure role-fit scoring and deterministic explanation generator."""

from typing import Any

from matching.config import (
    AVAILABILITY_OK_MAP,
    AVAILABILITY_REASON_PHRASES,
    SCORING_WEIGHTS,
    TOOL_MATCH_WEIGHT,
)
from matching.normalize import normalize_skill, normalize_skills
from models import HackathonRole, Profile, User


def _format_list_phrase(items: list[str]) -> str:
    if not items:
        return ""
    shown = items[:3]
    if len(shown) == 1:
        return shown[0]
    if len(shown) == 2:
        return f"{shown[0]} and {shown[1]}"
    return f"{', '.join(shown[:-1])}, and {shown[-1]}"


def role_fit(profile: Profile | None, role: HackathonRole) -> dict[str, Any]:
    """Compute weighted role fit in [0, 1] along with its transparent component breakdown."""
    if profile is None:
        return {
            "total": 0.0,
            "components": {
                "skill_overlap": 0.0,
                "role_preference": 0,
                "availability_ok": 0,
                "matched_skills": [],
                "matched_tools": [],
            },
        }

    needed_skills = normalize_skills(role.skills_needed)
    candidate_skills = set(normalize_skills(profile.skills))
    candidate_tools = set(normalize_skills(profile.tools))

    matched_skills: list[str] = []
    matched_tools: list[str] = []
    credit = 0.0

    for needed in needed_skills:
        if needed in candidate_skills:
            matched_skills.append(needed)
            credit += 1.0
        elif needed in candidate_tools:
            matched_tools.append(needed)
            credit += TOOL_MATCH_WEIGHT

    skill_overlap = (credit / len(needed_skills)) if needed_skills else 0.0
    skill_overlap = min(1.0, skill_overlap)

    wanted = normalize_skill(profile.role_wanted or "")
    target_role = normalize_skill(role.role_name or "")
    role_preference = 1 if (wanted and target_role and wanted == target_role) else 0

    availability_ok = AVAILABILITY_OK_MAP.get(profile.availability or "", 0)

    total = (
        SCORING_WEIGHTS["skill_overlap"] * skill_overlap
        + SCORING_WEIGHTS["role_preference"] * role_preference
        + SCORING_WEIGHTS["availability_ok"] * availability_ok
    )

    return {
        "total": round(total, 4),
        "components": {
            "skill_overlap": round(skill_overlap, 4),
            "role_preference": role_preference,
            "availability_ok": availability_ok,
            "matched_skills": matched_skills,
            "matched_tools": matched_tools,
        },
    }


def explain(
    candidate: User | Profile | None,
    role: HackathonRole,
    components: dict[str, Any],
    *,
    circles: dict[str, float] | None = None,
    matched_love: list[str] | None = None,
    discover_pending: bool = False,
) -> str:
    """Build one short, deterministic sentence naming the strongest circle and matched skills or keywords."""
    profile = getattr(candidate, "profile", candidate)
    matched_skills = list(components.get("matched_skills") or [])
    matched_tools = list(components.get("matched_tools") or [])
    role_preference = int(components.get("role_preference") or 0)
    availability_ok = int(components.get("availability_ok") or 0)

    if circles is not None:
        return _explain_ikigai(
            profile=profile,
            role=role,
            circles=circles,
            matched_skills=matched_skills,
            matched_tools=matched_tools,
            matched_love=list(matched_love or []),
            role_preference=role_preference,
            availability_ok=availability_ok,
            discover_pending=discover_pending,
        )

    clauses: list[str] = []
    if matched_skills:
        clauses.append(f"Covers {_format_list_phrase(matched_skills)} for {role.role_name}")
    elif matched_tools:
        clauses.append(f"Uses {_format_list_phrase(matched_tools)} for {role.role_name}")
    elif role_preference:
        clauses.append(f"Matches {role.role_name} role preference")
    else:
        clauses.append(f"Partial fit for {role.role_name}")

    if role_preference == 1 and (matched_skills or matched_tools):
        clauses.append("wants this role")

    availability_str = getattr(profile, "availability", "") or ""
    if availability_ok == 1:
        phrase = AVAILABILITY_REASON_PHRASES.get(availability_str, "free on weekends")
        clauses.append(phrase)
    elif availability_str:
        phrase = AVAILABILITY_REASON_PHRASES.get(availability_str, availability_str.lower())
        clauses.append(phrase)

    return "; ".join(clauses) + "."


def _explain_ikigai(
    *,
    profile: Profile | None,
    role: HackathonRole,
    circles: dict[str, float],
    matched_skills: list[str],
    matched_tools: list[str],
    matched_love: list[str],
    role_preference: int,
    availability_ok: int,
    discover_pending: bool,
) -> str:
    labels = {
        "love": "Love",
        "good_at": "Good at",
        "need": "Needed",
        "fit": "Fits you",
    }
    order = ("good_at", "love", "need", "fit") if discover_pending else ("love", "good_at", "need", "fit")
    candidates = [k for k in order if not (discover_pending and k == "love")]
    strongest = max(candidates, key=lambda name: (circles.get(name, 0.0), -order.index(name)))
    strongest_label = labels[strongest]

    evidence_parts: list[str] = []
    if matched_skills:
        evidence_parts.append(f"covers {_format_list_phrase(matched_skills)}")
    elif matched_tools:
        evidence_parts.append(f"uses {_format_list_phrase(matched_tools)}")

    if matched_love:
        evidence_parts.append(f"loves {_format_list_phrase(matched_love)}")

    if role_preference == 1:
        evidence_parts.append("wants this role")
    elif not evidence_parts:
        evidence_parts.append("supports this role")

    availability_str = getattr(profile, "availability", "") or ""
    if strongest == "fit" and availability_ok == 1:
        phrase = AVAILABILITY_REASON_PHRASES.get(availability_str, "free on weekends")
        evidence_parts.append(phrase)

    return f"Strongest in {strongest_label} for {role.role_name}: {', '.join(evidence_parts)}."
