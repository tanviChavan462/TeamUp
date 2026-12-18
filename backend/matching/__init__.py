"""Pure role-coverage and Ikigai sweet-spot matching engine for TeamUp (no LLM calls)."""

from matching.filters import check_requester_eligibility, eligible_candidates
from matching.ikigai import (
    compute_fit_score,
    compute_love_score,
    compute_need_score,
    compute_role_scarcity,
    score_ikigai,
)
from matching.normalize import normalize_skill, normalize_skills
from matching.scoring import explain, role_fit
from matching.team import suggest_team

__all__ = [
    "check_requester_eligibility",
    "compute_fit_score",
    "compute_love_score",
    "compute_need_score",
    "compute_role_scarcity",
    "eligible_candidates",
    "explain",
    "normalize_skill",
    "normalize_skills",
    "role_fit",
    "score_ikigai",
    "suggest_team",
]
