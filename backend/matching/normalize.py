"""Skill string normalization and small alias canonicalization."""

import re

# Small alias map so equivalent skill names match across seed data, profiles, and roles.
SKILL_ALIASES: dict[str, str] = {
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "next": "next.js",
    "nodejs": "node",
    "node.js": "node",
    "js": "javascript",
    "ts": "typescript",
    "py": "python",
    "postgres": "postgresql",
    "psql": "postgresql",
    "tailwind": "tailwind css",
    "tailwindcss": "tailwind css",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "ui / ux": "ui/ux",
    "ui ux": "ui/ux",
    "ux/ui": "ui/ux",
    "vscode": "vs code",
}


def normalize_skill(raw: str) -> str:
    """Trim, collapse internal spaces, lowercase, and resolve common tech aliases."""
    cleaned = re.sub(r"\s+", " ", raw.strip()).lower()
    if not cleaned:
        return ""
    return SKILL_ALIASES.get(cleaned, cleaned)


def normalize_skills(items: list[str] | tuple[str, ...] | None) -> list[str]:
    """Normalize and deduplicate a sequence of skill/tool labels while preserving order."""
    if not items:
        return []
    seen: dict[str, None] = {}
    for item in items:
        normalized = normalize_skill(item)
        if normalized:
            seen[normalized] = None
    return list(seen.keys())
