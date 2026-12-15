"""Database engine and session configuration for TeamUp."""

import os
from pathlib import Path
from typing import Generator
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Resolve backend/.env relative to this file so commands work from either repo root or backend/.
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)


def _normalize_database_url(raw_url: str) -> str:
    # Force psycopg2 explicitly (SQLAlchemy 2.1 defaults 'postgresql://' to psycopg3).
    if raw_url.startswith("postgres://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgres://") :]
    elif raw_url.startswith("postgresql://"):
        raw_url = "postgresql+psycopg2://" + raw_url[len("postgresql://") :]

    # If a literal '@' appears in the password, encode it so URL parsing splits on the host '@'.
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


def _get_database_url() -> str:
    raw_url = os.getenv("DATABASE_URL", "").strip()
    if not raw_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Add it to backend/.env before running database commands."
        )
    return _normalize_database_url(raw_url)


def _build_connect_args(database_url: str) -> dict[str, str]:
    # Managed Supabase Postgres requires TLS; enforce sslmode=require for remote hosts when omitted.
    parsed = urlparse(database_url)
    query = parse_qs(parsed.query)
    is_local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if "sslmode" not in query and not is_local:
        return {"sslmode": "require"}
    return {}


DATABASE_URL = _get_database_url()

# pool_pre_ping prevents stale-connection failures behind managed connection poolers.
engine = create_engine(
    DATABASE_URL,
    connect_args=_build_connect_args(DATABASE_URL),
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped database session and close it when finished."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
