"""Weights, thresholds, committed-team rules, and Ikigai compatibility tables."""

from constants import ALLOWED_WORKING_STYLES

# Phase 5 role-fit (Good At circle) weights — must sum to 1.0.
SCORING_WEIGHTS: dict[str, float] = {
    "skill_overlap": 0.5,
    "role_preference": 0.3,
    "availability_ok": 0.2,
}

# Phase 6 Ikigai four-circle weights — must sum to 1.0.
IKIGAI_WEIGHTS: dict[str, float] = {
    "love": 0.25,
    "good_at": 0.35,
    "need": 0.20,
    "fit": 0.20,
}

# Sub-weights inside Need and Fit circles — each dict sums to 1.0.
NEED_WEIGHTS: dict[str, float] = {
    "unfilled": 0.5,
    "scarcity": 0.5,
}

FIT_WEIGHTS: dict[str, float] = {
    "availability": 0.6,
    "working_style": 0.4,
}


def get_ikigai_weights(*, has_love_keywords: bool) -> dict[str, float]:
    """Return active Ikigai circle weights, renormalizing when love keywords are absent."""
    if has_love_keywords:
        return dict(IKIGAI_WEIGHTS)
    active = {k: v for k, v in IKIGAI_WEIGHTS.items() if k != "love"}
    total = sum(active.values())
    return {k: v / total for k, v in active.items()}


# Tools matching a needed skill count as half of a direct skill match.
TOOL_MATCH_WEIGHT: float = 0.5

# Maps exact values from backend/constants.py ALLOWED_AVAILABILITIES to hackathon-sprint readiness (1 or 0).
# Weekday-evening-only availability scores 0 because college hackathons require weekend/sprint overlap.
AVAILABILITY_OK_MAP: dict[str, int] = {
    "Weekends + Evenings (20 hrs/wk)": 1,
    "Weekends + Evenings (15 hrs/wk)": 1,
    "Full 36-hour hackathon sprint": 1,
    "Flexible full-weekend": 1,
    "Night owl + Full weekend": 1,
    "Evenings after 6 PM": 0,
}

AVAILABILITY_REASON_PHRASES: dict[str, str] = {
    "Weekends + Evenings (20 hrs/wk)": "free on weekends and evenings",
    "Weekends + Evenings (15 hrs/wk)": "free on weekends and evenings",
    "Full 36-hour hackathon sprint": "available for the full 36-hour sprint",
    "Flexible full-weekend": "free on weekends",
    "Night owl + Full weekend": "free on weekends and late nights",
    "Evenings after 6 PM": "evenings only",
}

# Working-style compatibility matrix using exact values from backend/constants.py ALLOWED_WORKING_STYLES.
# Assumptions:
# - Complementary pairs score highest (0.90-0.95): e.g., "Structured planner & communicator" pairs
#   naturally with "Rapid prototyper", "Design-first collaborator", "Deep-focus coder", and
#   "Research-oriented experimenter" by keeping scope tight while builders focus.
# - Identical styles score solidly (0.80): shared cadence helps, with slightly less diversity.
# - Clashing pairs score low (0.35-0.50): e.g., "Async nocturnal builder" clashes with sync-heavy
#   "Structured planner & communicator" (0.35) and interactive "Design-first collaborator" (0.45);
#   "Rapid prototyper" clashes mildly with slow "Deep-focus coder" (0.55) and open-ended research (0.70).
_STYLE_PAIR_SCORES: dict[frozenset[str], float] = {
    frozenset({"Rapid prototyper", "Structured planner & communicator"}): 0.95,
    frozenset({"Rapid prototyper", "Design-first collaborator"}): 0.95,
    frozenset({"Rapid prototyper", "Sprint-driven generalist"}): 0.85,
    frozenset({"Rapid prototyper", "Research-oriented experimenter"}): 0.70,
    frozenset({"Rapid prototyper", "Deep-focus coder"}): 0.55,
    frozenset({"Rapid prototyper", "Async nocturnal builder"}): 0.50,
    frozenset({"Structured planner & communicator", "Design-first collaborator"}): 0.95,
    frozenset({"Structured planner & communicator", "Deep-focus coder"}): 0.90,
    frozenset({"Structured planner & communicator", "Research-oriented experimenter"}): 0.90,
    frozenset({"Structured planner & communicator", "Sprint-driven generalist"}): 0.85,
    frozenset({"Structured planner & communicator", "Async nocturnal builder"}): 0.35,
    frozenset({"Research-oriented experimenter", "Deep-focus coder"}): 0.85,
    frozenset({"Research-oriented experimenter", "Sprint-driven generalist"}): 0.75,
    frozenset({"Research-oriented experimenter", "Design-first collaborator"}): 0.65,
    frozenset({"Research-oriented experimenter", "Async nocturnal builder"}): 0.70,
    frozenset({"Design-first collaborator", "Sprint-driven generalist"}): 0.90,
    frozenset({"Design-first collaborator", "Deep-focus coder"}): 0.75,
    frozenset({"Design-first collaborator", "Async nocturnal builder"}): 0.45,
    frozenset({"Async nocturnal builder", "Deep-focus coder"}): 0.80,
    frozenset({"Async nocturnal builder", "Sprint-driven generalist"}): 0.65,
    frozenset({"Sprint-driven generalist", "Deep-focus coder"}): 0.90,
}

WORKING_STYLE_COMPATIBILITY: dict[str, dict[str, float]] = {
    style_a: {
        style_b: (0.80 if style_a == style_b else _STYLE_PAIR_SCORES[frozenset({style_a, style_b})])
        for style_b in ALLOWED_WORKING_STYLES
    }
    for style_a in ALLOWED_WORKING_STYLES
}

# Application statuses that mean a student is already committed to a team for that hackathon.
COMMITTED_APPLICATION_STATUSES: tuple[str, ...] = ("team_formed", "applied", "result")
COMMITTED_INVITE_STATUS: str = "accepted"

DEFAULT_CANDIDATES_LIMIT: int = 20
MAX_CANDIDATES_LIMIT: int = 100
