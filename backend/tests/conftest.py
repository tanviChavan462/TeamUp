"""Shared pytest fixtures for TeamUp Phase 2 tests against Supabase Postgres."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, or_, select

# Ensure backend/ modules resolve cleanly regardless of where pytest is invoked from.
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from db import SessionLocal  # noqa: E402
from main import app  # noqa: E402
from models import Application, Invite, Profile, ProfileAnswer, User  # noqa: E402

TEST_PHONE_MIN = "+919999900000"
TEST_PHONE_MAX = "+919999900099"


def make_test_phone(index: int) -> str:
    """Generate a deterministic phone inside the reserved non-seed test range."""
    if not 0 <= index <= 99:
        raise ValueError("Test phone index must be between 0 and 99")
    return f"+9199999000{index:02d}"


def _cleanup_test_users() -> None:
    """Delete ONLY non-seed users in +919999900000..+919999900099 and their child rows."""
    with SessionLocal() as db:
        user_ids = list(
            db.scalars(
                select(User.id).where(
                    User.phone >= TEST_PHONE_MIN,
                    User.phone <= TEST_PHONE_MAX,
                    User.is_seed.is_(False),
                )
            )
        )
        if not user_ids:
            return
        db.execute(
            delete(Invite).where(
                or_(Invite.from_user_id.in_(user_ids), Invite.to_user_id.in_(user_ids))
            )
        )
        db.execute(delete(Application).where(Application.user_id.in_(user_ids)))
        db.execute(delete(ProfileAnswer).where(ProfileAnswer.user_id.in_(user_ids)))
        db.execute(delete(Profile).where(Profile.user_id.in_(user_ids)))
        db.execute(delete(User).where(User.id.in_(user_ids)))
        db.commit()


@pytest.fixture(autouse=True)
def isolate_test_users():
    _cleanup_test_users()
    yield
    _cleanup_test_users()


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def db_session():
    with SessionLocal() as db:
        yield db
