"""Weights, thresholds, committed-team rules, and availability mapping for Phase 5 matching."""

# Scoring weights must sum to 1.0.
SCORING_WEIGHTS: dict[str, float] = {
    "skill_overlap": 0.5,
    "role_preference": 0.3,
    "availability_ok": 0.2,
}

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

# Application statuses that mean a student is already committed to a team for that hackathon.
COMMITTED_APPLICATION_STATUSES: tuple[str, ...] = ("team_formed", "applied", "result")
COMMITTED_INVITE_STATUS: str = "accepted"

DEFAULT_CANDIDATES_LIMIT: int = 20
MAX_CANDIDATES_LIMIT: int = 100
