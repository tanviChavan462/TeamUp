"""Pure role-coverage matching engine for TeamUp (no LLM calls)."""

from matching.filters import check_requester_eligibility, eligible_candidates
from matching.normalize import normalize_skill, normalize_skills
from matching.scoring import explain, role_fit
from matching.team import suggest_team

__all__ = [
    "check_requester_eligibility",
    "eligible_candidates",
    "explain",
    "normalize_skill",
    "normalize_skills",
    "role_fit",
    "suggest_team",
]
