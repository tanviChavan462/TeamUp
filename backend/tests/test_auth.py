"""Phase 2 tests for authentication, JWT validation, lockout, and config guards."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from config import load_settings, settings
from constants import ALLOWED_AVAILABILITIES, ALLOWED_ROLES, ALLOWED_WORKING_STYLES
from models import Profile, User
from tests.conftest import make_test_phone


def _valid_profile_payload() -> dict:
    return {
        "skills": [" React ", "TypeScript", "react"],
        "tools": ["VS Code", "Git", "git"],
        "role_wanted": ALLOWED_ROLES[0],
        "working_style": ALLOWED_WORKING_STYLES[0],
        "availability": ALLOWED_AVAILABILITIES[0],
        "past_hackathons": 2,
        "github_url": "https://github.com/teamup-test-user",
        "bio": "Test builder profile",
    }


def test_config_fails_when_required_env_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/db")
    monkeypatch.delenv("JWT_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        load_settings(use_dotenv=False)

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("JWT_SECRET", "some-secret")
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        load_settings(use_dotenv=False)


def test_signup_without_profile_and_phone_normalization(client, db_session) -> None:
    # 10-digit local format with spaces normalizes to +91XXXXXXXXXX.
    resp = client.post(
        "/auth/signup",
        json={
            "name": "  Asha Test  ",
            "phone": "99999 00001",
            "pin": "4829",
            "college": "  IIT Bombay  ",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["name"] == "Asha Test"
    assert data["user"]["college"] == "IIT Bombay"
    assert "pin_hash" not in resp.text
    assert "phone" not in data["user"]

    user = db_session.scalar(select(User).where(User.phone == make_test_phone(1)))
    assert user is not None
    assert user.is_seed is False
    assert user.pin_hash.startswith("$2b$")
    assert user.pin_hash != "4829"
    assert db_session.get(Profile, user.id) is None


def test_signup_with_profile_creates_both_atomically(client, db_session) -> None:
    resp = client.post(
        "/auth/signup",
        json={
            "name": "Rohan Test",
            "phone": "+91 99999 00002",
            "pin": "7391",
            "college": "NIT Surathkal",
            "profile": _valid_profile_payload(),
        },
    )
    assert resp.status_code == 201
    user_id = resp.json()["user"]["id"]

    profile = db_session.get(Profile, user_id)
    assert profile is not None
    assert profile.skills == ["react", "typescript"]
    assert profile.tools == ["vs code", "git"]


def test_signup_with_invalid_profile_creates_no_user(client, db_session) -> None:
    bad_profile = _valid_profile_payload()
    bad_profile["github_url"] = "https://gitlab.com/not-github"

    resp = client.post(
        "/auth/signup",
        json={
            "name": "Rollback Test",
            "phone": make_test_phone(3),
            "pin": "4829",
            "college": "BITS Pilani",
            "profile": bad_profile,
        },
    )
    assert resp.status_code == 422
    assert "github_url" in resp.json()["detail"]
    assert db_session.scalar(select(User).where(User.phone == make_test_phone(3))) is None


def test_signup_duplicate_phone_returns_409(client) -> None:
    payload = {
        "name": "First User",
        "phone": "9999900004",
        "pin": "4829",
        "college": "VIT Vellore",
    }
    assert client.post("/auth/signup", json=payload).status_code == 201

    dup = client.post(
        "/auth/signup",
        json={**payload, "phone": "+91 99999 00004", "name": "Second User"},
    )
    assert dup.status_code == 409
    assert dup.json() == {"detail": "An account with this phone already exists"}


@pytest.mark.parametrize("weak_pin", ["1111", "999999", "1234", "123456", "0000", "000000", "123", "1234567", "abcd"])
def test_signup_weak_pin_rejected(client, weak_pin: str) -> None:
    resp = client.post(
        "/auth/signup",
        json={
            "name": "Pin Test",
            "phone": make_test_phone(5),
            "pin": weak_pin,
            "college": "DTU Delhi",
        },
    )
    assert resp.status_code == 422
    assert "pin" in resp.json()["detail"]


@pytest.mark.parametrize("bad_phone", ["5999900006", "999990006", "+19999900006", "not-a-phone", "+910000000000"])
def test_signup_bad_phone_rejected(client, bad_phone: str) -> None:
    resp = client.post(
        "/auth/signup",
        json={
            "name": "Phone Test",
            "phone": bad_phone,
            "pin": "4829",
            "college": "DTU Delhi",
        },
    )
    assert resp.status_code == 422
    assert "phone" in resp.json()["detail"]


def test_login_success_and_generic_401_for_wrong_pin_or_unknown_phone(client) -> None:
    client.post(
        "/auth/signup",
        json={
            "name": "Login User",
            "phone": make_test_phone(7),
            "pin": "5832",
            "college": "IIIT Hyderabad",
        },
    )

    ok = client.post("/auth/login", json={"phone": "99999 00007", "pin": "5832"})
    assert ok.status_code == 200
    assert "access_token" in ok.json()
    assert ok.json()["user"]["name"] == "Login User"
    assert "pin_hash" not in ok.text

    wrong_pin = client.post("/auth/login", json={"phone": make_test_phone(7), "pin": "9999"})
    unknown_phone = client.post("/auth/login", json={"phone": make_test_phone(8), "pin": "5832"})
    assert wrong_pin.status_code == 401
    assert unknown_phone.status_code == 401
    assert wrong_pin.json() == unknown_phone.json() == {"detail": "Invalid phone or PIN"}


def test_login_lockout_after_5_wrong_pins_and_blocks_correct_pin(client) -> None:
    client.post(
        "/auth/signup",
        json={
            "name": "Lock User",
            "phone": make_test_phone(9),
            "pin": "6472",
            "college": "IIT Bombay",
        },
    )

    for _ in range(4):
        r = client.post("/auth/login", json={"phone": make_test_phone(9), "pin": "1111"})
        assert r.status_code == 401

    fifth = client.post("/auth/login", json={"phone": make_test_phone(9), "pin": "1111"})
    assert fifth.status_code == 423
    assert "minute" in fifth.json()["detail"].lower()

    # Correct PIN must still be rejected with 423 while locked.
    correct_while_locked = client.post("/auth/login", json={"phone": make_test_phone(9), "pin": "6472"})
    assert correct_while_locked.status_code == 423
    assert "minute" in correct_while_locked.json()["detail"].lower()


def test_correct_login_resets_failed_attempts_counter(client, db_session) -> None:
    client.post(
        "/auth/signup",
        json={
            "name": "Reset User",
            "phone": make_test_phone(10),
            "pin": "8392",
            "college": "NIT Surathkal",
        },
    )

    for _ in range(3):
        assert client.post("/auth/login", json={"phone": make_test_phone(10), "pin": "0000"}).status_code == 401

    assert client.post("/auth/login", json={"phone": make_test_phone(10), "pin": "8392"}).status_code == 200

    db_session.expire_all()
    user = db_session.scalar(select(User).where(User.phone == make_test_phone(10)))
    assert user is not None
    assert user.failed_attempts == 0
    assert user.locked_until is None

    # Another 3 wrong PINs should not lock because counter was reset.
    for _ in range(3):
        assert client.post("/auth/login", json={"phone": make_test_phone(10), "pin": "0000"}).status_code == 401


def test_expired_tampered_and_deleted_user_tokens_return_401(client, db_session) -> None:
    signup = client.post(
        "/auth/signup",
        json={
            "name": "Token User",
            "phone": make_test_phone(11),
            "pin": "9274",
            "college": "VIT Vellore",
        },
    )
    user_id = signup.json()["user"]["id"]
    token = signup.json()["access_token"]

    expired_token = jwt.encode(
        {
            "sub": str(user_id),
            "iat": int((datetime.now(timezone.utc) - timedelta(days=8)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(minutes=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm="HS256",
    )
    expired_resp = client.get("/profile/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired_resp.status_code == 401
    assert expired_resp.headers.get("www-authenticate") == "Bearer"

    tampered_resp = client.get("/profile/me", headers={"Authorization": f"Bearer {token}tampered"})
    assert tampered_resp.status_code == 401
    assert tampered_resp.headers.get("www-authenticate") == "Bearer"

    # Valid token for a deleted user must return 401.
    user = db_session.get(User, user_id)
    db_session.delete(user)
    db_session.commit()

    deleted_resp = client.get("/profile/me", headers={"Authorization": f"Bearer {token}"})
    assert deleted_resp.status_code == 401
    assert deleted_resp.headers.get("www-authenticate") == "Bearer"


def test_openapi_security_schemes_and_endpoint_locks(client) -> None:
    schema = client.get("/openapi.json").json()
    schemes = schema["components"]["securitySchemes"]
    assert "HTTPBearer" in schemes
    assert schemes["HTTPBearer"]["type"] == "http"
    assert schemes["HTTPBearer"]["scheme"] == "bearer"

    paths = schema["paths"]
    assert paths["/profile/me"]["get"]["security"] == [{"HTTPBearer": []}]
    assert paths["/profile/me"]["put"]["security"] == [{"HTTPBearer": []}]

    for public_path, method in (
        ("/health", "get"),
        ("/auth/signup", "post"),
        ("/auth/login", "post"),
        ("/hackathons", "get"),
        ("/hackathons/{hackathon_id}", "get"),
    ):
        assert "security" not in paths[public_path][method]
