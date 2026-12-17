"""Environment configuration loaded from backend/.env with fail-fast startup checks."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from constants import CORS_ORIGINS, JWT_ALGORITHM, JWT_EXPIRE_DAYS

# Resolve backend/.env relative to this file so commands work from repo root or backend/.
ENV_PATH = Path(__file__).resolve().parent / ".env"


def _normalize_database_url(raw_url: str) -> str:
    # Force psycopg2 explicitly because SQLAlchemy 2.1 defaults 'postgresql://' to psycopg3.
    if raw_url.startswith("postgres://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgres://") :]
    elif raw_url.startswith("postgresql://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgresql://") :]

    # Encode literal '@' in the password so URL parsing splits on the host '@'.
    scheme_sep = raw_url.find("://")
    if scheme_sep != -1:
        scheme = raw_url[:scheme_sep]
        rest = raw_url[scheme_sep + 3 :]
        slash_idx = rest.find("/")
        authority = rest if slash_idx == -1 else rest[:slash_idx]
        suffix = "" if slash_idx == -1 else rest[slash_idx:]
        if authority.count("@") > 1:
            userinfo, hostport = authority.rsplit("@", 1)
            if ":" in userinfo:
                user, password = userinfo.split(":", 1)
                raw_url = f"{scheme}://{user}:{password.replace('@', '%40')}@{hostport}{suffix}"
    return raw_url


@dataclass(frozen=True)
class Settings:
    # repr=False prevents accidental secret leakage in logs or tracebacks.
    database_url: str = field(repr=False)
    jwt_secret: str = field(repr=False)
    jwt_algorithm: str = JWT_ALGORITHM
    jwt_expire_days: int = JWT_EXPIRE_DAYS
    cors_origins: tuple[str, ...] = CORS_ORIGINS


def load_settings(*, use_dotenv: bool = True) -> Settings:
    """Validate required environment variables and return immutable app settings."""
    if use_dotenv:
        load_dotenv(dotenv_path=ENV_PATH)

    raw_db_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_db_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Add it to backend/.env before starting the app."
        )

    jwt_secret = os.getenv("JWT_SECRET", "").strip()
    if not jwt_secret:
        raise RuntimeError(
            "JWT_SECRET is not set. Add it to backend/.env before starting the app."
        )

    return Settings(
        database_url=_normalize_database_url(raw_db_url),
        jwt_secret=jwt_secret,
    )


settings = load_settings()
