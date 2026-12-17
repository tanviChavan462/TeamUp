"""Shared domain vocabulary and policy constants for TeamUp."""

# Exact values from seed.py so seed profiles, API validation, frontend, and matching share one vocabulary.
ALLOWED_ROLES: tuple[str, ...] = (
    "Frontend Developer",
    "Backend Developer",
    "Full-Stack Developer",
    "ML Engineer",
    "AI Engineer",
    "AI / Computer Vision Engineer",
    "Mobile App Developer",
    "UI/UX Designer",
    "Pitch & Product Lead",
    "Product & Pitch Lead",
)

ALLOWED_WORKING_STYLES: tuple[str, ...] = (
    "Rapid prototyper",
    "Structured planner & communicator",
    "Research-oriented experimenter",
    "Design-first collaborator",
    "Async nocturnal builder",
    "Sprint-driven generalist",
    "Deep-focus coder",
)

ALLOWED_AVAILABILITIES: tuple[str, ...] = (
    "Weekends + Evenings (20 hrs/wk)",
    "Weekends + Evenings (15 hrs/wk)",
    "Full 36-hour hackathon sprint",
    "Evenings after 6 PM",
    "Flexible full-weekend",
    "Night owl + Full weekend",
)

DISALLOWED_PINS: frozenset[str] = frozenset({"1234", "123456", "0000", "000000"})

MAX_FAILED_LOGIN_ATTEMPTS = 5
LOCKOUT_MINUTES = 15

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_DAYS = 7

CORS_ORIGINS: tuple[str, ...] = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)
