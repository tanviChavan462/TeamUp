"""Database engine and session configuration for TeamUp."""

from typing import Generator
from urllib.parse import parse_qs, urlparse

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from config import settings


def _build_connect_args(database_url: str) -> dict[str, str]:
    # Managed Supabase Postgres requires TLS; enforce sslmode=require for remote hosts when omitted.
    parsed = urlparse(database_url)
    query = parse_qs(parsed.query)
    is_local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if "sslmode" not in query and not is_local:
        return {"sslmode": "require"}
    return {}


# pool_pre_ping prevents stale-connection failures behind managed connection poolers.
engine = create_engine(
    settings.database_url,
    connect_args=_build_connect_args(settings.database_url),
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
