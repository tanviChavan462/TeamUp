"""Phase 2 tests for public hackathon endpoints and /health."""


def test_health_endpoint(client) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "connected"}


def test_list_hackathons_public_and_sorted_by_deadline(client) -> None:
    resp = client.get("/hackathons")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) >= 3

    deadlines = [item["deadline"] for item in items]
    assert deadlines == sorted(deadlines)

    first = items[0]
    for key in (
        "id",
        "name",
        "deadline",
        "mode",
        "location",
        "team_size_min",
        "team_size_max",
        "open_to_all_colleges",
        "eligible_college",
        "roles_count",
    ):
        assert key in first
    assert first["roles_count"] >= 4


def test_get_hackathon_detail_and_unknown_404(client) -> None:
    items = client.get("/hackathons").json()
    target = items[0]

    detail_resp = client.get(f"/hackathons/{target['id']}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["id"] == target["id"]
    assert detail["name"] == target["name"]
    assert "description" in detail
    assert len(detail["roles"]) == target["roles_count"]
    assert {"role_name", "skills_needed", "count_needed"} <= set(detail["roles"][0].keys())

    missing = client.get("/hackathons/9999999")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Hackathon not found"}


def test_cors_allows_only_configured_vite_origins(client) -> None:
    allowed = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    blocked = client.get("/health", headers={"Origin": "https://evil.example.com"})
    assert "access-control-allow-origin" not in blocked.headers

