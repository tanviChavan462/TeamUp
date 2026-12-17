"""Phase 2 tests for authenticated /profile/me endpoints and validation."""

from constants import ALLOWED_AVAILABILITIES, ALLOWED_ROLES, ALLOWED_WORKING_STYLES
from tests.conftest import make_test_phone


def _signup_and_headers(client, phone_idx: int, name: str = "Profile Tester") -> tuple[int, dict[str, str]]:
    resp = client.post(
        "/auth/signup",
        json={
            "name": name,
            "phone": make_test_phone(phone_idx),
            "pin": "4927",
            "college": "IIT Bombay",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    return data["user"]["id"], {"Authorization": f"Bearer {data['access_token']}"}


def test_profile_requires_authentication(client) -> None:
    for resp in (
        client.get("/profile/me"),
        client.put("/profile/me", json={}),
        client.get("/profile/me", headers={"Authorization": "Basic abc123"}),
        client.get("/profile/me", headers={"Authorization": "Bearer "}),
        client.get("/profile/me", headers={"Authorization": "Bearer not-a-jwt"}),
    ):
        assert resp.status_code == 401
        assert resp.headers.get("www-authenticate") == "Bearer"
        assert isinstance(resp.json().get("detail"), str)


def test_get_profile_empty_valid_object_before_creation(client) -> None:
    user_id, headers = _signup_and_headers(client, 20, name="Empty Profile")
    resp = client.get("/profile/me", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == {
        "user_id": user_id,
        "name": "Empty Profile",
        "college": "IIT Bombay",
        "skills": [],
        "tools": [],
        "role_wanted": None,
        "working_style": None,
        "availability": None,
        "past_hackathons": 0,
        "github_url": None,
        "bio": None,
    }
    assert "pin_hash" not in resp.text


def test_put_then_get_profile_normalizes_and_persists(client) -> None:
    user_id, headers = _signup_and_headers(client, 21, name="Saved Profile")

    put_resp = client.put(
        "/profile/me",
        headers=headers,
        json={
            "skills": [" Python ", "FastAPI", "python", "PostgreSQL"],
            "tools": [" Git", "Docker", "DOCKER "],
            "role_wanted": ALLOWED_ROLES[1],
            "working_style": ALLOWED_WORKING_STYLES[1],
            "availability": ALLOWED_AVAILABILITIES[1],
            "past_hackathons": 3,
            "github_url": "https://github.com/saved-builder",
            "bio": "  Backend builder ready to ship.  ",
        },
    )
    assert put_resp.status_code == 200
    expected = {
        "user_id": user_id,
        "name": "Saved Profile",
        "college": "IIT Bombay",
        "skills": ["python", "fastapi", "postgresql"],
        "tools": ["git", "docker"],
        "role_wanted": ALLOWED_ROLES[1],
        "working_style": ALLOWED_WORKING_STYLES[1],
        "availability": ALLOWED_AVAILABILITIES[1],
        "past_hackathons": 3,
        "github_url": "https://github.com/saved-builder",
        "bio": "Backend builder ready to ship.",
    }
    assert put_resp.json() == expected
    assert "pin_hash" not in put_resp.text

    get_resp = client.get("/profile/me", headers=headers)
    assert get_resp.status_code == 200
    assert get_resp.json() == expected


def test_profile_validation_errors_name_failing_field(client) -> None:
    _, headers = _signup_and_headers(client, 22)
    base = {
        "skills": ["python"],
        "tools": ["git"],
        "role_wanted": ALLOWED_ROLES[0],
        "working_style": ALLOWED_WORKING_STYLES[0],
        "availability": ALLOWED_AVAILABILITIES[0],
        "past_hackathons": 1,
        "github_url": "https://github.com/valid-user",
        "bio": "Valid bio",
    }

    cases = [
        ({**base, "skills": [f"skill{i}" for i in range(21)]}, "skills"),
        ({**base, "tools": ["x" * 41]}, "tools"),
        ({**base, "role_wanted": "Wizard"}, "role_wanted"),
        ({**base, "working_style": "Chaotic"}, "working_style"),
        ({**base, "availability": "Never"}, "availability"),
        ({**base, "past_hackathons": 101}, "past_hackathons"),
        ({**base, "github_url": "http://github.com/not-https"}, "github_url"),
        ({**base, "bio": "a" * 501}, "bio"),
    ]
    for payload, expected_field in cases:
        resp = client.put("/profile/me", headers=headers, json=payload)
        assert resp.status_code == 422
        assert expected_field in resp.json()["detail"]


def test_user_cannot_read_or_modify_another_users_profile(client) -> None:
    user_a_id, headers_a = _signup_and_headers(client, 23, name="User A")
    user_b_id, headers_b = _signup_and_headers(client, 24, name="User B")

    b_payload = {
        "skills": ["figma"],
        "tools": ["figma"],
        "role_wanted": ALLOWED_ROLES[7],
        "working_style": ALLOWED_WORKING_STYLES[3],
        "availability": ALLOWED_AVAILABILITIES[4],
        "past_hackathons": 2,
    }
    assert client.put("/profile/me", headers=headers_b, json=b_payload).status_code == 200

    # Attempting to pass User B's user_id must be rejected and never alter User B's profile.
    attempt = client.put(
        "/profile/me",
        headers=headers_a,
        json={**b_payload, "user_id": user_b_id, "past_hackathons": 99},
    )
    assert attempt.status_code == 422
    assert "user_id" in attempt.json()["detail"]

    # User A's GET only returns User A, and User B remains untouched.
    assert client.get("/profile/me", headers=headers_a).json()["user_id"] == user_a_id
    b_after = client.get("/profile/me", headers=headers_b).json()
    assert b_after["user_id"] == user_b_id
    assert b_after["past_hackathons"] == 2
