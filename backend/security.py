"""Password/PIN hashing and JWT token helpers."""

from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from config import settings


def hash_pin(pin: str) -> str:
    """Hash a validated PIN with bcrypt using a fresh random salt."""
    return bcrypt.hashpw(pin.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_pin(pin: str, pin_hash: str) -> bool:
    """Constant-time verification of a plaintext PIN against a bcrypt hash."""
    try:
        return bcrypt.checkpw(pin.encode("utf-8"), pin_hash.encode("utf-8"))
    except ValueError:
        return False


# Precompute once so unknown-phone login attempts still pay full bcrypt cost against timing leaks.
_DUMMY_PIN_HASH = hash_pin("000000")


def run_dummy_pin_check(pin: str) -> None:
    """Perform a dummy bcrypt check when an account does not exist."""
    verify_pin(pin, _DUMMY_PIN_HASH)


def create_token(user_id: int) -> str:
    """Mint an HS256 JWT valid for 7 days."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.jwt_expire_days)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    """Decode and validate an HS256 JWT, raising PyJWTError on expiry or tampering."""
    return jwt.decode(
        token,
        settings.jwt_secret,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "iat", "exp"]},
    )
