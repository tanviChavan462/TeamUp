"""Pure Ikigai four-circle scoring (Love, Good at, Needed, Fits you) with no LLM calls."""

import re
from typing import Any

from matching.config import (
    AVAILABILITY_OK_MAP,
    FIT_WEIGHTS,
    NEED_WEIGHTS,
    WORKING_STYLE_COMPATIBILITY,
    get_ikigai_weights,
)
from matching.normalize import normalize_skill, normalize_skills
from matching.scoring import explain, role_fit
from models import Hackathon, HackathonRole, Profile, User

_DESCRIPTION_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "across",
        "around",
        "build",
        "building",
        "focused",
        "for",
        "from",
        "in",
        "into",
        "of",
        "on",
        "or",
        "solve",
        "that",
        "the",
        "their",
        "this",
        "to",
        "tools",
        "with",
        "your",
    }
)


def _tokenize_phrase(text: str | None, *, filter_stopwords: bool) -> list[str]:
    """Extract normalized unigrams and adjacent bigrams from role or description text."""
    if not text:
        return []
    raw_words = re.findall(r"[a-z0-9][a-z0-9+#./-]*", text.lower())
    words = [normalize_skill(w.strip(".,;:!?()[]")) for w in raw_words]
    words = [w for w in words if w and (not filter_stopwords or w not in _DESCRIPTION_STOPWORDS)]

    tokens: list[str] = list(words)
    for i in range(len(words) - 1):
        tokens.append(normalize_skill(f"{words[i]} {words[i + 1]}"))
    return tokens


def _build_love_target_tokens(role: HackathonRole, hackathon: Hackathon | None) -> set[str]:
    """Collect normalized tokens from role name, role skills_needed, and hackathon description."""
    tokens: set[str] = set()

    if role.role_name:
        full_role = normalize_skill(role.role_name)
        if full_role:
            tokens.add(full_role)
        tokens.update(_tokenize_phrase(role.role_name, filter_stopwords=True))

    for skill in role.skills_needed or []:
        norm = normalize_skill(skill)
        if norm:
            tokens.add(norm)
        tokens.update(_tokenize_phrase(skill, filter_stopwords=True))

    if hackathon and hackathon.description:
        tokens.update(_tokenize_phrase(hackathon.description, filter_stopwords=True))

    return tokens


def compute_love_score(
    profile: Profile | None,
    role: HackathonRole,
    hackathon: Hackathon | None,
) -> tuple[float, list[str], bool]:
    """Return (love_score 0..1, matched_love_keywords, has_love_keywords)."""
    love_keywords = normalize_skills(getattr(profile, "love_keywords", None) if profile else None)
    if not love_keywords:
        return 0.0, [], False

    target_tokens = _build_love_target_tokens(role, hackathon)
    if not target_tokens:
        return 0.0, [], True

    matched: list[str] = []
    for kw in love_keywords:
        if kw in target_tokens:
            matched.append(kw)
            continue
        # Allow multi-word love keywords (e.g. "mobile apps") to match if any core word aligns.
        parts = _tokenize_phrase(kw, filter_stopwords=True)
        if any(part in target_tokens for part in parts):
            matched.append(kw)

    score = min(1.0, len(matched) / len(love_keywords))
    return round(score, 4), matched, True


def compute_role_scarcity(
    role: HackathonRole, eligible_pool: list[User]
) -> float:
    """Compute scarcity in [0, 1] as 1 - (eligible with any skill overlap / pool size)."""
    pool_size = len(eligible_pool)
    if pool_size == 0:
        return 1.0

    with_overlap = 0
    for user in eligible_pool:
        fit = role_fit(user.profile, role)
        if fit["components"]["skill_overlap"] > 0:
            with_overlap += 1

    scarcity = 1.0 - (with_overlap / pool_size)
    return round(max(0.0, min(1.0, scarcity)), 4)


def compute_need_score(*, unfilled: bool, scarcity: float) -> float:
    """Return Need circle score in [0, 1]. Outside team context, unfilled defaults to True."""
    unfilled_val = 1.0 if unfilled else 0.0
    clamped_scarcity = max(0.0, min(1.0, scarcity))
    score = (
        NEED_WEIGHTS["unfilled"] * unfilled_val
        + NEED_WEIGHTS["scarcity"] * clamped_scarcity
    )
    return round(max(0.0, min(1.0, score)), 4)


def _style_compatibility(style_a: str | None, style_b: str | None) -> float:
    if not style_a or not style_b:
        return 0.5
    row = WORKING_STYLE_COMPATIBILITY.get(style_a)
    if row is None:
        return 0.5
    return row.get(style_b, 0.5)


def compute_fit_score(
    profile: Profile | None,
    team_working_styles: list[str] | tuple[str, ...],
) -> float:
    """Return Fit circle score in [0, 1] combining availability (0.6) and style compatibility (0.4)."""
    availability_ok = float(AVAILABILITY_OK_MAP.get(getattr(profile, "availability", "") or "", 0))

    candidate_style = getattr(profile, "working_style", None) if profile else None
    valid_team_styles = [s for s in team_working_styles if s]

    if not valid_team_styles:
        # No teammates chosen before this user yet (e.g., requester placed first).
        style_compat = 1.0
    else:
        style_compat = sum(
            _style_compatibility(candidate_style, team_style)
            for team_style in valid_team_styles
        ) / len(valid_team_styles)

    score = (
        FIT_WEIGHTS["availability"] * availability_ok
        + FIT_WEIGHTS["working_style"] * style_compat
    )
    return round(max(0.0, min(1.0, score)), 4)


def score_ikigai(
    candidate: User | Profile | None,
    role: HackathonRole,
    hackathon: Hackathon | None,
    *,
    role_scarcity: float = 1.0,
    unfilled: bool = True,
    team_working_styles: list[str] | tuple[str, ...] = (),
) -> dict[str, Any]:
    """Compute all four Ikigai circles, sweet_spot (0..100), discover_pending, and explanation."""
    profile = getattr(candidate, "profile", candidate)

    love, matched_love, has_love = compute_love_score(profile, role, hackathon)
    good_at_result = role_fit(profile, role)
    good_at = good_at_result["total"]
    need = compute_need_score(unfilled=unfilled, scarcity=role_scarcity)
    fit = compute_fit_score(profile, team_working_styles)

    circles = {
        "love": love,
        "good_at": round(good_at, 4),
        "need": need,
        "fit": fit,
    }
    weights = get_ikigai_weights(has_love_keywords=has_love)
    raw_total = sum(weights[name] * circles[name] for name in weights)
    raw_total = max(0.0, min(1.0, raw_total))
    sweet_spot = round(raw_total * 100, 1)
    discover_pending = not has_love

    reason = explain(
        candidate,
        role,
        good_at_result["components"],
        circles=circles,
        matched_love=matched_love,
        discover_pending=discover_pending,
    )

    return {
        "sweet_spot_raw": round(raw_total, 4),
        "sweet_spot": sweet_spot,
        "circles": circles,
        "discover_pending": discover_pending,
        "matched_love_keywords": matched_love,
        "good_at_components": good_at_result["components"],
        "reason": reason,
    }
