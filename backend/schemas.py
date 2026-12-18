"""Pydantic request/response models and field validators for TeamUp Phase 2."""

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from constants import (
    ALLOWED_AVAILABILITIES,
    ALLOWED_ROLES,
    ALLOWED_WORKING_STYLES,
    DISALLOWED_PINS,
)

_INDIAN_LOCAL_RE = re.compile(r"^[6-9]\d{9}$")
_INDIAN_E164_RE = re.compile(r"^\+91[6-9]\d{9}$")
_PIN_DIGITS_RE = re.compile(r"^\d{4,6}$")


def normalize_phone(raw: object) -> str:
    """Accept 10-digit Indian mobile numbers or +91 numbers (with spaces) and normalize to +91XXXXXXXXXX."""
    if not isinstance(raw, str):
        raise ValueError("must be a string")
    compact = re.sub(r"\s+", "", raw)
    if _INDIAN_LOCAL_RE.fullmatch(compact):
        return f"+91{compact}"
    if _INDIAN_E164_RE.fullmatch(compact):
        return compact
    raise ValueError(
        "must be a valid 10-digit Indian mobile number starting with 6-9 (e.g. 9876543210 or +919876543210)"
    )


def validate_signup_pin(raw: object) -> str:
    """Enforce 4-6 digits and block all-same-digit or trivial sequence PINs."""
    if not isinstance(raw, str):
        raise ValueError("must be a string of 4 to 6 digits")
    if not _PIN_DIGITS_RE.fullmatch(raw):
        raise ValueError("must be 4 to 6 digits")
    if len(set(raw)) == 1 or raw in DISALLOWED_PINS:
        raise ValueError("is too weak; avoid repeated digits or trivial sequences like 1234 or 0000")
    return raw


def _clean_string(raw: object, *, min_len: int, max_len: int) -> str:
    if not isinstance(raw, str):
        raise ValueError("must be a string")
    trimmed = raw.strip()
    if len(trimmed) < min_len or len(trimmed) > max_len:
        raise ValueError(f"must be between {min_len} and {max_len} characters")
    return trimmed


def _clean_tag_list(raw: object) -> list[str]:
    if not isinstance(raw, list):
        raise ValueError("must be a list of strings")
    if len(raw) > 20:
        raise ValueError("must contain at most 20 items")
    cleaned: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            raise ValueError("each item must be a string")
        normalized = item.strip().lower()
        if not 1 <= len(normalized) <= 40:
            raise ValueError("each item must be 1 to 40 characters")
        cleaned.append(normalized)
    # Preserve order while deduplicating.
    return list(dict.fromkeys(cleaned))


def _validate_choice(raw: object, allowed: tuple[str, ...]) -> str:
    if not isinstance(raw, str):
        raise ValueError("must be a string")
    trimmed = raw.strip()
    if trimmed not in allowed:
        raise ValueError(f"must be one of: {', '.join(allowed)}")
    return trimmed


class ProfileUpsert(BaseModel):
    # Forbid extra fields so user_id can never be supplied or accepted in the body.
    model_config = ConfigDict(extra="forbid")

    skills: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    role_wanted: str
    working_style: str
    availability: str
    past_hackathons: int = Field(default=0, ge=0, le=100)
    github_url: Optional[str] = None
    bio: Optional[str] = None

    @field_validator("skills", "tools", mode="before")
    @classmethod
    def validate_tag_lists(cls, value: object) -> list[str]:
        return _clean_tag_list(value)

    @field_validator("role_wanted", mode="before")
    @classmethod
    def validate_role(cls, value: object) -> str:
        return _validate_choice(value, ALLOWED_ROLES)

    @field_validator("working_style", mode="before")
    @classmethod
    def validate_style(cls, value: object) -> str:
        return _validate_choice(value, ALLOWED_WORKING_STYLES)

    @field_validator("availability", mode="before")
    @classmethod
    def validate_availability(cls, value: object) -> str:
        return _validate_choice(value, ALLOWED_AVAILABILITIES)

    @field_validator("github_url", mode="before")
    @classmethod
    def validate_github_url(cls, value: object) -> Optional[str]:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("must be a string")
        trimmed = value.strip()
        if not trimmed:
            return None
        if not trimmed.startswith("https://github.com/"):
            raise ValueError("must start with https://github.com/")
        if len(trimmed) > 255 or any(ch.isspace() for ch in trimmed):
            raise ValueError("must be a valid GitHub URL under 255 characters")
        return trimmed

    @field_validator("bio", mode="before")
    @classmethod
    def validate_bio(cls, value: object) -> Optional[str]:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("must be a string")
        trimmed = value.strip()
        if len(trimmed) > 500:
            raise ValueError("must be at most 500 characters")
        return trimmed or None


class SignupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    phone: str
    pin: str
    college: str
    profile: Optional[ProfileUpsert] = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> str:
        return _clean_string(value, min_len=2, max_len=60)

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value: object) -> str:
        return normalize_phone(value)

    @field_validator("pin", mode="before")
    @classmethod
    def validate_pin(cls, value: object) -> str:
        return validate_signup_pin(value)

    @field_validator("college", mode="before")
    @classmethod
    def validate_college(cls, value: object) -> str:
        return _clean_string(value, min_len=2, max_len=100)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phone: str
    pin: str = Field(min_length=1, max_length=32)

    @field_validator("phone", mode="before")
    @classmethod
    def validate_phone(cls, value: object) -> str:
        return normalize_phone(value)


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    college: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class ProfileResponse(BaseModel):
    user_id: int
    name: str
    college: str
    skills: list[str]
    tools: list[str]
    role_wanted: Optional[str] = None
    working_style: Optional[str] = None
    availability: Optional[str] = None
    past_hackathons: int = 0
    github_url: Optional[str] = None
    bio: Optional[str] = None


class HackathonListItem(BaseModel):
    id: int
    name: str
    deadline: datetime
    mode: str
    location: Optional[str] = None
    team_size_min: int
    team_size_max: int
    open_to_all_colleges: bool
    eligible_college: Optional[str] = None
    roles_count: int


class HackathonRoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role_name: str
    skills_needed: list[str]
    count_needed: int


class HackathonDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    deadline: datetime
    mode: str
    location: Optional[str] = None
    team_size_min: int
    team_size_max: int
    open_to_all_colleges: bool
    eligible_college: Optional[str] = None
    description: str
    roles: list[HackathonRoleOut]


class CandidateProfileSummary(BaseModel):
    """Public-safe teammate summary; never includes phone, pin_hash, or auth metadata."""

    id: int
    name: str
    college: str
    skills: list[str]
    tools: list[str]
    role_wanted: Optional[str] = None
    working_style: Optional[str] = None
    github_url: Optional[str] = None
    bio: Optional[str] = None


class FitComponents(BaseModel):
    skill_overlap: float
    role_preference: int
    availability_ok: int
    matched_skills: list[str]
    matched_tools: list[str]


class IkigaiCircles(BaseModel):
    love: float
    good_at: float
    need: float
    fit: float


class RankedCandidateOut(BaseModel):
    user: CandidateProfileSummary
    role_id: int
    role_name: str
    skills_needed: list[str]
    score: float
    sweet_spot: float
    circles: IkigaiCircles
    discover_pending: bool
    matched_love_keywords: list[str] = Field(default_factory=list)
    components: FitComponents
    reason: str


class ExcludedCandidateOut(BaseModel):
    id: int
    name: str
    college: str
    reason: str


class HackathonCandidatesResponse(BaseModel):
    hackathon_id: int
    role_filter: Optional[str] = None
    candidates: list[RankedCandidateOut]
    excluded: list[ExcludedCandidateOut]


class TeamMemberOut(BaseModel):
    user: CandidateProfileSummary
    is_requester: bool
    role_id: int
    role_name: str
    skills_needed: list[str]
    score: float
    sweet_spot: float
    circles: IkigaiCircles
    discover_pending: bool
    matched_love_keywords: list[str] = Field(default_factory=list)
    components: FitComponents
    reason: str


class UncoveredRoleOut(BaseModel):
    role_id: int
    role_name: str
    skills_needed: list[str]
    needed: int
    filled: int
    reason: str


class SuggestTeamResponse(BaseModel):
    hackathon_id: int
    hackathon_name: str
    team_size: int
    team_size_min: int
    team_size_max: int
    roles_needed_total: int
    roles_covered_total: int
    coverage_percent: int
    warning: Optional[str] = None
    members: list[TeamMemberOut]
    uncovered_roles: list[UncoveredRoleOut]


class EligibilityResponse(BaseModel):
    hackathon_id: int
    eligible: bool
    reason: str


class DiscoverAnswersRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: list[str]

    @field_validator("answers", mode="before")
    @classmethod
    def validate_answers(cls, value: object) -> list[str]:
        if not isinstance(value, list) or len(value) != 4:
            raise ValueError("must contain exactly 4 answers")
        cleaned: list[str] = []
        for idx, item in enumerate(value, start=1):
            if not isinstance(item, str):
                raise ValueError(f"answer {idx} must be a string")
            trimmed = item.strip()
            if len(trimmed) > 500:
                raise ValueError(f"answer {idx} must be at most 500 characters")
            cleaned.append(trimmed)
        return cleaned


class DiscoverExtractRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: Optional[list[str]] = None

    @field_validator("answers", mode="before")
    @classmethod
    def validate_optional_answers(cls, value: object) -> Optional[list[str]]:
        if value is None:
            return None
        return DiscoverAnswersRequest.validate_answers(value)


class DiscoverExtractResponse(BaseModel):
    love: list[str]
    good_at: list[str]
    source: str


class DiscoverKeywordsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    love: list[object] = Field(default_factory=list)
    good_at: list[object] = Field(default_factory=list)


class DiscoverMeResponse(BaseModel):
    answers: list[str]
    love: list[str]
    good_at: list[str]
    completed: bool
