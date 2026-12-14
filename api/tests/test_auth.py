"""
Unit and Integration Tests for Prohori AI Fail-Closed Authentication,
Full Read/Write Auth Matrix, Signed Session Cookies, and Ask Rate Limiting.
"""

from __future__ import annotations

import pytest
import pytest_asyncio
from app.auth import ensure_auth_configured
from app.database import Base, engine
from app.main import app
from httpx import ASGITransport, AsyncClient


@pytest_asyncio.fixture
async def setup_auth_db():
    from app.routes.analyst import _ask_limiter
    from app.routes.auth import _login_limiter

    _ask_limiter.reset()
    _login_limiter.reset()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    _ask_limiter.reset()
    _login_limiter.reset()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.mark.asyncio
async def test_fail_closed_when_key_unset_and_not_demo_mode(monkeypatch, setup_auth_db):
    """Startup & every protected route fail closed when PROHORI_API_KEY is unset and DEMO_MODE is false."""
    monkeypatch.delenv("PROHORI_API_KEY", raising=False)
    monkeypatch.setenv("DEMO_MODE", "false")

    with pytest.raises(RuntimeError, match="PROHORI_API_KEY"):
        ensure_auth_configured("Test Event API")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        assert (await client.get("/")).status_code == 200
        assert (await client.get("/healthz")).status_code == 200
        sess = await client.get("/auth/session")
        assert sess.status_code == 200
        assert sess.json()["authenticated"] is False
        assert sess.json()["auth_required"] is True

        for method, path in [
            ("GET", "/events"),
            ("GET", "/devices"),
            ("GET", "/analyst/incidents"),
            ("GET", "/audit"),
            ("GET", "/ratelimiter/denylist"),
            ("GET", "/sovereignty/status"),
            ("GET", "/knowledge/T1110.001"),
            ("POST", "/events"),
            ("POST", "/analyst/ask"),
        ]:
            resp = await client.request(method, path)
            assert resp.status_code == 401, f"{method} {path} should fail closed (401), got {resp.status_code}"


@pytest.mark.asyncio
async def test_auth_explicit_demo_mode_allowed(monkeypatch, setup_auth_db):
    """When DEMO_MODE=true is explicitly set with no key, local demo routes work."""
    monkeypatch.delenv("PROHORI_API_KEY", raising=False)
    monkeypatch.setenv("DEMO_MODE", "true")
    ensure_auth_configured("Test Demo API")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/events", json={
            "source": "honeypot",
            "severity": "low",
            "type": "test_demo_mode_allowed",
            "details": {"source_ip": "10.0.0.1"},
        })
        assert resp.status_code == 201


@pytest.mark.asyncio
async def test_auth_matrix_and_cookie_session_flow(monkeypatch, setup_auth_db):
    """Every non-public route rejects unauthenticated calls; session cookie login grants access cleanly."""
    test_key = "secure-prohori-token-12345"
    monkeypatch.setenv("PROHORI_API_KEY", test_key)
    monkeypatch.setenv("DEMO_MODE", "false")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Seed one event using X-API-Key so we have a valid event ID
        ev_resp = await client.post(
            "/events",
            headers={"X-API-Key": test_key},
            json={
                "source": "honeypot",
                "severity": "high",
                "type": "brute_force_suspected",
                "details": {"source_ip": "192.168.1.99"},
            },
        )
        assert ev_resp.status_code == 201
        ev_id = ev_resp.json()["id"]

        # 2. Public allowlist stays open
        assert (await client.get("/")).status_code == 200
        assert (await client.get("/healthz")).status_code == 200
        assert (await client.get("/auth/session")).status_code == 200

        # 3. Full Read & Write Auth Matrix without credentials -> 401
        protected_calls: list[tuple[str, str, dict | None]] = [
            ("GET", "/events", None),
            ("GET", f"/events/{ev_id}", None),
            ("GET", "/devices", None),
            ("GET", "/analyst/incidents", None),
            ("GET", "/analyst/knowledge/T1110.001", None),
            ("GET", "/knowledge/T1110.001", None),
            ("GET", "/audit", None),
            ("GET", "/ratelimiter/denylist", None),
            ("GET", "/sovereignty/status", None),
            ("GET", "/pitchdeck", None),
            ("GET", "/architecture", None),
            ("POST", "/events", {"source": "honeypot", "severity": "low", "type": "t", "details": {}}),
            ("POST", "/analyst/ask", {"query": "hello", "language": "en"}),
            ("POST", "/analyst/ask/stream", {"query": "hello", "language": "en"}),
            ("POST", f"/analyst/triage/{ev_id}", None),
            ("POST", "/devices/scan", None),
            ("POST", "/devices/register", {"device_id": "d1"}),
            ("POST", "/audit/approve", {"action_id": "a1", "target": "198.51.100.1", "action_type": "DROP"}),
            ("DELETE", "/ratelimiter/denylist/198.51.100.1", None),
            ("POST", "/sovereignty/toggle", {"mode": "local"}),
            ("POST", "/demo/reset", None),
        ]
        for method, path, body in protected_calls:
            r = await client.request(method, path, json=body)
            assert r.status_code == 401, f"Expected 401 on {method} {path}, got {r.status_code}"

        # 4. Wrong key login fails with 401
        bad_login = await client.post("/auth/login", json={"api_key": "wrong-key"})
        assert bad_login.status_code == 401

        # 5. Valid key login issues signed HttpOnly prohori_session cookie
        ok_login = await client.post("/auth/login", json={"api_key": test_key})
        assert ok_login.status_code == 200
        assert ok_login.json()["authenticated"] is True
        set_cookie_hdr = ok_login.headers.get("set-cookie", "")
        assert "prohori_session=" in set_cookie_hdr
        assert "HttpOnly" in set_cookie_hdr

        # Cookie alone authenticates read & write routes without X-API-Key header
        assert (await client.get("/events")).status_code == 200
        assert (await client.get("/devices")).status_code == 200
        assert (await client.post("/analyst/ask", json={"query": "summarize", "language": "en"})).status_code == 200

        # 6. Logout clears session cookie
        out = await client.post("/auth/logout")
        assert out.status_code == 200
        assert "cookies" in out.headers.get("clear-site-data", "")
        assert (await client.get("/events")).status_code == 401


@pytest.mark.asyncio
async def test_ask_analyst_rate_limited(monkeypatch, setup_auth_db):
    """Authenticated caller exceeding /analyst/ask threshold receives HTTP 429."""
    test_key = "ask-rate-limit-key"
    monkeypatch.setenv("PROHORI_API_KEY", test_key)
    monkeypatch.setenv("DEMO_MODE", "false")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        headers = {"X-API-Key": test_key}
        statuses = []
        for _ in range(18):
            r = await client.post("/analyst/ask", json={"query": "status?", "language": "en"}, headers=headers)
            statuses.append(r.status_code)
        assert 200 in statuses
        assert 429 in statuses
