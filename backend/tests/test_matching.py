"""Phase 5 tests for pure matching logic and authenticated matching endpoints."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import delete, select

from constants import ALLOWED_AVAILABILITIES, ALLOWED_ROLES, ALLOWED_WORKING_STYLES
from matching.config import SCORING_WEIGHTS
from matching.filters import eligible_candidates
from matching.normalize import normalize_skill
from matching.scoring import explain, role_fit
from matching.team import suggest_team
from models import Application, Hackathon, HackathonRole, Invite, Profile, User
from security import create_token, hash_pin
from tests.conftest import make_test_phone


@pytest.fixture()
def temp_hackathon_factory(db_session):
    created_ids: list[int] = []

    def _create(
        *,
        name: str,
        team_size_min: int = 2,
        team_size_max: int = 4,
        open_to_all_colleges: bool = True,
        eligible_college: str | None = None,
        roles: list[dict],
    ) -> Hackathon:
        hackathon = Hackathon(
            name=name,
            deadline=datetime.now(timezone.utc) + timedelta(days=30),
            mode="online",
            location="Remote",
            team_size_min=team_size_min,
            team_size_max=team_size_max,
            open_to_all_colleges=open_to_all_colleges,
            eligible_college=eligible_college,
            description="Temporary matching test hackathon",
        )
        db_session.add(hackathon)
        db_session.flush()

        for role_def in roles:
            db_session.add(
                HackathonRole(
                    hackathon_id=hackathon.id,
                    role_name=role_def["role_name"],
                    skills_needed=role_def["skills_needed"],
                    count_needed=role_def.get("count_needed", 1),
                )
            )
        db_session.commit()
        db_session.refresh(hackathon)
        created_ids.append(hackathon.id)
        return hackathon

    yield _create

    if created_ids:
        db_session.execute(delete(Invite).where(Invite.hackathon_id.in_(created_ids)))
        db_session.execute(delete(Application).where(Application.hackathon_id.in_(created_ids)))
        db_session.execute(delete(HackathonRole).where(HackathonRole.hackathon_id.in_(created_ids)))
        db_session.execute(delete(Hackathon).where(Hackathon.id.in_(created_ids)))
        db_session.commit()


def _create_user_with_profile(
    db_session,
    *,
    phone_idx: int,
    name: str,
    college: str = "IIT Bombay",
    skills: list[str] | None = None,
    tools: list[str] | None = None,
    role_wanted: str = ALLOWED_ROLES[0],
    working_style: str = ALLOWED_WORKING_STYLES[0],
    availability: str = ALLOWED_AVAILABILITIES[2],
    with_profile: bool = True,
) -> User:
    user = User(
        name=name,
        phone=make_test_phone(phone_idx),
        pin_hash=hash_pin("5924"),
        college=college,
        is_seed=False,
    )
    db_session.add(user)
    db_session.flush()

    if with_profile:
        db_session.add(
            Profile(
                user_id=user.id,
                skills=skills if skills is not None else [],
                tools=tools if tools is not None else [],
                role_wanted=role_wanted,
                working_style=working_style,
                availability=availability,
                past_hackathons=2,
                github_url=f"https://github.com/test-match-{phone_idx}",
                bio="Matching test user",
            )
        )
    db_session.commit()
    db_session.refresh(user)
    return user


def _auth_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_token(user.id)}"}


def _scan_json_keys(obj) -> set[str]:
    keys: set[str] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            keys.add(k)
            keys.update(_scan_json_keys(v))
    elif isinstance(obj, list):
        for item in obj:
            keys.update(_scan_json_keys(item))
    return keys


def test_weights_sum_to_one() -> None:
    assert sum(SCORING_WEIGHTS.values()) == pytest.approx(1.0)


def test_skill_normalization_and_empty_skills_needed() -> None:
    assert normalize_skill(" ReactJS ") == "react"
    assert normalize_skill("react") == "react"
    assert normalize_skill("Node.js") == "node"
    assert normalize_skill("JS") == "javascript"
    assert normalize_skill("py") == "python"

    profile = Profile(
        user_id=1,
        skills=["ReactJS", "py"],
        tools=["Node.js"],
        role_wanted="Frontend Developer",
        working_style=ALLOWED_WORKING_STYLES[0],
        availability=ALLOWED_AVAILABILITIES[2],
    )
    role = HackathonRole(
        id=1,
        hackathon_id=1,
        role_name="Frontend Developer",
        skills_needed=["react", "python", "node"],
        count_needed=1,
    )
    fit = role_fit(profile, role)
    # 2 direct skills + 0.5 tool match out of 3 needed = 2.5 / 3
    assert fit["components"]["skill_overlap"] == pytest.approx(2.5 / 3, rel=1e-3)
    assert fit["components"]["role_preference"] == 1
    assert fit["components"]["availability_ok"] == 1
    assert "react" in fit["components"]["matched_skills"]
    assert "node" in fit["components"]["matched_tools"]

    empty_role = HackathonRole(
        id=2,
        hackathon_id=1,
        role_name="Frontend Developer",
        skills_needed=[],
        count_needed=1,
    )
    empty_fit = role_fit(profile, empty_role)
    assert empty_fit["components"]["skill_overlap"] == 0.0
    assert empty_fit["total"] == pytest.approx(0.5)
    assert "Frontend Developer" in explain(profile, empty_role, empty_fit["components"])


def test_perfect_fit_candidate_ranks_first(client, db_session, temp_hackathon_factory) -> None:
    requester = _create_user_with_profile(
        db_session,
        phone_idx=40,
        name="Requester Alpha",
        role_wanted="Pitch & Product Lead",
        skills=["pitching"],
    )
    perfect = _create_user_with_profile(
        db_session,
        phone_idx=41,
        name="Perfect Rust Builder",
        role_wanted="Backend Developer",
        skills=["rust", "wasm", "grpc"],
        availability=ALLOWED_AVAILABILITIES[2],
    )
    hackathon = temp_hackathon_factory(
        name="Test Systems Hack",
        roles=[
            {"role_name": "Backend Developer", "skills_needed": ["rust", "wasm", "grpc"], "count_needed": 1},
            {"role_name": "Pitch & Product Lead", "skills_needed": ["pitching"], "count_needed": 1},
        ],
    )

    resp = client.get(
        f"/hackathons/{hackathon.id}/candidates",
        params={"role": "Backend Developer"},
        headers=_auth_headers(requester),
    )
    assert resp.status_code == 200
    cands = resp.json()["candidates"]
    assert len(cands) > 0
    assert cands[0]["user"]["id"] == perfect.id
    # Score now reflects Ikigai sweet_spot (with good_at circle preserved at 1.0).
    assert cands[0]["circles"]["good_at"] == 1.0
    assert 80.0 <= cands[0]["sweet_spot"] <= 100.0
    assert cands[0]["score"] == pytest.approx(cands[0]["sweet_spot"] / 100, abs=1e-3)


def test_college_exclusion_requester_exclusion_and_accepted_invite_exclusion(
    client, db_session, temp_hackathon_factory
) -> None:
    requester = _create_user_with_profile(
        db_session,
        phone_idx=42,
        name="NIT Requester",
        college="NIT Surathkal",
        role_wanted="Frontend Developer",
        skills=["react"],
    )
    other_college = _create_user_with_profile(
        db_session,
        phone_idx=43,
        name="Other College User",
        college="IIT Madras",
        role_wanted="Backend Developer",
        skills=["python", "fastapi"],
    )
    committed_user = _create_user_with_profile(
        db_session,
        phone_idx=44,
        name="Committed NIT User",
        college="NIT Surathkal",
        role_wanted="Backend Developer",
        skills=["python", "fastapi"],
    )
    declined_user = _create_user_with_profile(
        db_session,
        phone_idx=45,
        name="Declined NIT User",
        college="NIT Surathkal",
        role_wanted="Backend Developer",
        skills=["python", "fastapi"],
    )
    valid_nit = _create_user_with_profile(
        db_session,
        phone_idx=46,
        name="Available NIT User",
        college="NIT Surathkal",
        role_wanted="Backend Developer",
        skills=["python", "fastapi"],
    )
    invite_sender = _create_user_with_profile(
        db_session,
        phone_idx=52,
        name="Committed Sender User",
        college="NIT Surathkal",
        role_wanted="Frontend Developer",
        skills=["react"],
    )
    app_committed = _create_user_with_profile(
        db_session,
        phone_idx=53,
        name="App Team Formed User",
        college="NIT Surathkal",
        role_wanted="Backend Developer",
        skills=["node"],
    )
    hackathon = temp_hackathon_factory(
        name="NIT Only Test Hack",
        open_to_all_colleges=False,
        eligible_college="NIT Surathkal",
        roles=[
            {"role_name": "Frontend Developer", "skills_needed": ["react"], "count_needed": 1},
            {"role_name": "Backend Developer", "skills_needed": ["python", "fastapi"], "count_needed": 1},
        ],
    )

    # Mark committed_user & invite_sender via accepted invite, and app_committed via team_formed application.
    db_session.add(
        Invite(
            from_user_id=invite_sender.id,
            to_user_id=committed_user.id,
            hackathon_id=hackathon.id,
            role_name="Backend Developer",
            status="accepted",
        )
    )
    db_session.add(
        Application(
            user_id=app_committed.id,
            hackathon_id=hackathon.id,
            status="team_formed",
        )
    )
    # Mark declined_user as having declined an invite from requester for this hackathon.
    db_session.add(
        Invite(
            from_user_id=requester.id,
            to_user_id=declined_user.id,
            hackathon_id=hackathon.id,
            role_name="Backend Developer",
            status="declined",
        )
    )
    db_session.commit()

    # Pure function check + API check
    eligible, excluded = eligible_candidates(db_session, hackathon, requester)
    eligible_ids = {u.id for u in eligible}
    excluded_by_id = {item.user.id: item.reason for item in excluded}

    assert valid_nit.id in eligible_ids
    assert requester.id not in eligible_ids
    assert other_college.id not in eligible_ids
    assert committed_user.id not in eligible_ids
    assert invite_sender.id not in eligible_ids
    assert app_committed.id not in eligible_ids
    assert declined_user.id not in eligible_ids

    assert "Restricted to NIT Surathkal" in excluded_by_id[other_college.id]
    assert "committed" in excluded_by_id[committed_user.id].lower()
    assert "committed" in excluded_by_id[app_committed.id].lower()
    assert "declined" in excluded_by_id[declined_user.id].lower()

    resp = client.get(f"/hackathons/{hackathon.id}/candidates", headers=_auth_headers(requester))
    assert resp.status_code == 200
    body = resp.json()
    api_cand_ids = {c["user"]["id"] for c in body["candidates"]}
    assert valid_nit.id in api_cand_ids
    assert requester.id not in api_cand_ids
    assert other_college.id not in api_cand_ids
    assert committed_user.id not in api_cand_ids
    assert app_committed.id not in api_cand_ids

    # Requester from another college is ineligible on /eligibility and blocked with 403 on /suggest-team.
    elig_resp = client.get(
        f"/hackathons/{hackathon.id}/eligibility", headers=_auth_headers(other_college)
    )
    assert elig_resp.status_code == 200
    assert elig_resp.json()["eligible"] is False
    assert "NIT Surathkal" in elig_resp.json()["reason"]

    blocked_team = client.get(
        f"/hackathons/{hackathon.id}/suggest-team", headers=_auth_headers(other_college)
    )
    assert blocked_team.status_code == 403


def test_suggest_team_multi_count_impossible_role_cap_and_determinism(
    client, db_session, temp_hackathon_factory
) -> None:
    requester = _create_user_with_profile(
        db_session,
        phone_idx=47,
        name="Team Lead Requester",
        college="Test Uni Only",
        role_wanted="Pitch & Product Lead",
        skills=["pitching"],
    )
    be1 = _create_user_with_profile(
        db_session,
        phone_idx=48,
        name="Backend One",
        college="Test Uni Only",
        role_wanted="Backend Developer",
        skills=["python", "fastapi"],
    )
    be2 = _create_user_with_profile(
        db_session,
        phone_idx=49,
        name="Backend Two",
        college="Test Uni Only",
        role_wanted="Backend Developer",
        skills=["python", "postgresql"],
    )
    fe1 = _create_user_with_profile(
        db_session,
        phone_idx=50,
        name="Frontend One",
        college="Test Uni Only",
        role_wanted="Frontend Developer",
        skills=["react"],
    )

    # 1 + 2 + 1 + 1 = 5 needed slots, capped at team_size_max = 4, and one impossible role.
    hackathon = temp_hackathon_factory(
        name="Multi Slot & Impossible Hack",
        open_to_all_colleges=False,
        eligible_college="Test Uni Only",
        team_size_min=2,
        team_size_max=4,
        roles=[
            {"role_name": "Pitch & Product Lead", "skills_needed": ["pitching"], "count_needed": 1},
            {"role_name": "Backend Developer", "skills_needed": ["python", "fastapi"], "count_needed": 2},
            {"role_name": "Frontend Developer", "skills_needed": ["react"], "count_needed": 1},
            {"role_name": "Quantum Specialist", "skills_needed": ["qiskit", "cuda"], "count_needed": 1},
        ],
    )

    run1 = client.get(f"/hackathons/{hackathon.id}/suggest-team", headers=_auth_headers(requester))
    run2 = client.get(f"/hackathons/{hackathon.id}/suggest-team", headers=_auth_headers(requester))
    assert run1.status_code == 200
    assert run1.json() == run2.json()  # Deterministic across runs

    data = run1.json()
    member_ids = [m["user"]["id"] for m in data["members"]]
    assert len(member_ids) == len(set(member_ids))  # No user appears twice
    assert data["team_size"] <= hackathon.team_size_max  # Never exceeds team_size_max
    assert data["team_size"] == 4
    assert member_ids[0] == requester.id

    backend_members = [m["user"]["id"] for m in data["members"] if m["role_name"] == "Backend Developer"]
    assert set(backend_members) == {be1.id, be2.id}  # count_needed=2 filled by 2 distinct users
    assert any(m["user"]["id"] == fe1.id for m in data["members"])

    uncovered_names = [u["role_name"] for u in data["uncovered_roles"]]
    assert uncovered_names == ["Quantum Specialist"]
    assert data["roles_covered_total"] == 4
    assert data["roles_needed_total"] == 5
    assert data["coverage_percent"] == 80


def test_privacy_and_authentication_guards(client, db_session) -> None:
    hackathon = db_session.scalar(select(Hackathon).order_by(Hackathon.id.asc()).limit(1))
    assert hackathon is not None

    # Unauthenticated calls must return 401.
    for path in (
        f"/hackathons/{hackathon.id}/eligibility",
        f"/hackathons/{hackathon.id}/candidates",
        f"/hackathons/{hackathon.id}/suggest-team",
    ):
        resp = client.get(path)
        assert resp.status_code == 401

    requester = _create_user_with_profile(
        db_session,
        phone_idx=51,
        name="Privacy Checker",
        college="NIT Surathkal",
        role_wanted="Backend Developer",
        skills=["python", "fastapi"],
    )
    headers = _auth_headers(requester)

    for path in (
        f"/hackathons/{hackathon.id}/eligibility",
        f"/hackathons/{hackathon.id}/candidates",
        f"/hackathons/{hackathon.id}/suggest-team",
    ):
        resp = client.get(path, headers=headers)
        assert resp.status_code == 200
        keys = _scan_json_keys(resp.json())
        assert "phone" not in keys
        assert "pin_hash" not in keys
        assert "pin" not in keys
        assert "+91" not in resp.text

    # Unknown hackathon returns 404 on all three endpoints.
    for suffix in ("eligibility", "candidates", "suggest-team"):
        assert client.get(f"/hackathons/9999999/{suffix}", headers=headers).status_code == 404
