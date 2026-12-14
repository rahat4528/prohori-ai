"""
Comprehensive Security, Reliability, Persistence, and Failure-Injection Tests for Prohori AI.
Verifies P0/P1 remediations across Alert Engine, Auth, Sovereignty, Proxy Spoofing, and DB persistence.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from analyst.agents.triage import TriageAgent, triage_agent
from analyst.ask import analyst_assistant
from analyst.providers import GeminiProvider, GroqProvider, OllamaProvider, set_sovereignty_mode
from analyst.providers.base import LLMProvider
from analyst.redaction import redact_string
from api.app.database import Base, engine
from api.app.db_models import BlockedIPRecord
from api.app.main import _recent_fingerprints, _restore_persisted_denylist, app
from sensors.discovery.guard import TargetAllowlistGuard
from sensors.ratelimiter.limiter import default_limiter


@pytest_asyncio.fixture
async def setup_db():
    _recent_fingerprints.clear()
    default_limiter.reset()
    set_sovereignty_mode("local")
    triage_agent.refresh_provider()
    analyst_assistant.refresh_provider()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    _recent_fingerprints.clear()
    default_limiter.reset()
    set_sovereignty_mode("local")
    triage_agent.refresh_provider()
    analyst_assistant.refresh_provider()


@pytest.mark.asyncio
async def test_newly_protected_endpoints_enforce_api_key(monkeypatch, setup_db):
    """Ensure every state-mutating and scan endpoint enforces X-API-Key when PROHORI_API_KEY is set."""
    monkeypatch.setenv("PROHORI_API_KEY", "super-secret-judge-key")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r_ev = await client.post(
            "/events",
            headers={"X-API-Key": "super-secret-judge-key"},
            json={
                "source": "honeypot",
                "severity": "high",
                "type": "login_attempt",
                "details": {"source_ip": "198.51.100.10"},
            },
        )
        assert r_ev.status_code == 201
        ev_id = r_ev.json()["id"]

        # Unauthorized requests without key MUST fail with 401
        assert (await client.post("/demo/reset")).status_code == 401
        assert (await client.post("/devices/scan")).status_code == 401
        assert (
            await client.post(
                "/devices/register", json={"device_id": "d1", "device_name": "attacker"}
            )
        ).status_code == 401
        assert (await client.post(f"/analyst/triage/{ev_id}")).status_code == 401
        assert (await client.delete("/ratelimiter/denylist/198.51.100.10")).status_code == 401

        # Authorized requests with matching key MUST succeed
        headers = {"X-API-Key": "super-secret-judge-key"}
        assert (await client.post(f"/analyst/triage/{ev_id}", headers=headers)).status_code == 200
        assert (
            await client.delete("/ratelimiter/denylist/198.51.100.10", headers=headers)
        ).status_code == 200
        assert (await client.post("/demo/reset", headers=headers)).status_code == 200


def test_websocket_stream_enforces_api_key_when_set(monkeypatch):
    """WebSocket /stream rejects unauthenticated connections and query-string secrets, and accepts X-API-Key header."""
    monkeypatch.setenv("PROHORI_API_KEY", "ws-secret-key")
    monkeypatch.setenv("DEMO_MODE", "false")
    with TestClient(app) as client:
        with pytest.raises((WebSocketDisconnect, Exception)):
            with client.websocket_connect("/stream"):
                pass
        # P1-6: URL query param tokens are rejected so credentials cannot leak into access logs
        with pytest.raises((WebSocketDisconnect, Exception)):
            with client.websocket_connect("/stream?api_key=ws-secret-key"):
                pass
        with client.websocket_connect("/stream", headers={"X-API-Key": "ws-secret-key"}) as ws:
            msg = ws.receive_json()
            assert msg["type"] == "connection_established"


@pytest.mark.asyncio
async def test_idempotent_event_ingestion_and_alert_storm_deduplication(setup_db):
    """Verify server-generated IDs, P0-7 validation caps, Idempotency-Key retries, and dedup."""
    transport = ASGITransport(app=app)
    idem_key = f"idem-{uuid4()}"
    payload = {
        "source": "honeypot",
        "severity": "medium",
        "type": "brute_force_storm",
        "details": {"source_ip": "203.0.113.55", "target_path": "/login", "username_tried": "root"},
    }
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # P0-7: Client-supplied analyst verdicts, out-of-window ts, and oversized details MUST be rejected
        forged = await client.post("/events", json={**payload, "analyst": {"severity": "low", "provider": "forged"}})
        assert forged.status_code == 422

        stale_ts = (datetime.now(UTC) - timedelta(hours=2)).isoformat()
        stale_resp = await client.post("/events", json={**payload, "ts": stale_ts})
        assert stale_resp.status_code == 422

        oversized = await client.post("/events", json={**payload, "details": {"blob": "x" * 70_000}})
        assert oversized.status_code == 422

        r1 = await client.post("/events", json=payload, headers={"Idempotency-Key": idem_key})
        assert r1.status_code == 201
        server_id = r1.json()["id"]

        # Exact same Idempotency-Key is idempotent
        r2 = await client.post("/events", json=payload, headers={"Idempotency-Key": idem_key})
        assert r2.status_code == 201
        assert r2.json()["id"] == server_id

        # Second identical flood event inside dedup window groups cleanly
        flood_payload = {
            "source": "honeypot",
            "severity": "medium",
            "type": "brute_force_storm",
            "details": {"source_ip": "203.0.113.55", "target_path": "/login", "username_tried": "root"},
        }
        r3 = await client.post("/events", json=flood_payload)
        assert r3.status_code == 201
        d3 = r3.json()
        assert d3["id"] == server_id
        assert d3["details"]["occurrence_count"] == 2
        assert d3["details"]["deduplicated"] is True

        # Only 1 row persisted instead of 3 duplicates
        listing = await client.get("/events")
        assert listing.json()["total"] == 1
        # Returned timestamp always ends with Z or +00:00 (explicit UTC)
        assert listing.json()["events"][0]["ts"].endswith(("Z", "+00:00"))


@pytest.mark.asyncio
async def test_owner_anti_lockout_and_denylist_restart_persistence(setup_db):
    """Verify operator cannot self-block or block allowlisted IPs, and blocks survive restart."""
    default_limiter.add_to_allowlist("10.50.0.0/24")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Self-block attempt (ASGITransport client host is 127.0.0.1) is refused
        self_resp = await client.post(
            "/audit/approve",
            json={
                "action_id": "act-self",
                "target": "127.0.0.1",
                "action_type": "FIREWALL_BLOCK_IP",
                "operator_id": "owner-01",
            },
        )
        assert self_resp.status_code == 400
        assert "Safety refusal" in self_resp.json()["detail"]

        # 2. Protected CIDR IP cannot be blocked either
        cidr_resp = await client.post(
            "/audit/approve",
            json={
                "action_id": "act-allow",
                "target": "10.50.0.42",
                "action_type": "FIREWALL_BLOCK_IP",
                "operator_id": "owner-01",
            },
        )
        assert cidr_resp.status_code == 400

        # 3. Valid attacker IP block persists to BlockedIPRecord and audit_logs
        ok_resp = await client.post(
            "/audit/approve",
            json={
                "action_id": "act-ext",
                "target": "198.51.100.77",
                "action_type": "FIREWALL_BLOCK_IP",
                "operator_id": "owner-01",
                "ttl_seconds": 600,
            },
        )
        assert ok_resp.status_code == 200
        assert "198.51.100.77" in default_limiter.denylist

    # Simulate app restart: wipe in-memory limiter, insert an already-expired DB record too
    default_limiter.reset()
    assert "198.51.100.77" not in default_limiter.denylist

    from api.app.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        session.add(
            BlockedIPRecord(
                ip="198.51.100.88",
                reason="Expired test block",
                expires_at=datetime.now(UTC) - timedelta(seconds=30),
                active=True,
            )
        )
        await session.commit()

    await _restore_persisted_denylist()
    assert "198.51.100.77" in default_limiter.denylist
    assert "198.51.100.88" not in default_limiter.denylist


@pytest.mark.asyncio
async def test_multiple_incidents_same_ip_containment_does_not_crash(setup_db):
    """Ensure approve_countermeasure updates multiple ACTIVE incidents for same IP without MultipleResultsFound."""
    from api.app.database import AsyncSessionLocal
    from api.app.db_models import IncidentRecord

    async with AsyncSessionLocal() as session:
        session.add(
            IncidentRecord(
                incident_id="INC-2026-MULTI-1",
                source_ip="203.0.113.200",
                severity="high",
                status="ACTIVE",
                event_count=2,
            )
        )
        session.add(
            IncidentRecord(
                incident_id="INC-2026-MULTI-2",
                source_ip="203.0.113.200",
                severity="critical",
                status="ACTIVE",
                event_count=4,
            )
        )
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/audit/approve",
            json={
                "action_id": "act-multi",
                "target": "203.0.113.200",
                "action_type": "FIREWALL_BLOCK_IP",
                "operator_id": "soc-lead",
            },
        )
        assert resp.status_code == 200


@pytest.mark.asyncio
async def test_sovereignty_killswitch_and_provider_reload(monkeypatch, setup_db):
    """Verify local sovereignty mode blocks cloud API egress and reloads live providers."""
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaDummyTestKeyForMocking123456789012345")
    set_sovereignty_mode("local")

    gemini = GeminiProvider(api_key="dummy-key")
    groq = GroqProvider(api_key="dummy-key")

    with pytest.raises(PermissionError, match="blocked"):
        await gemini.generate("Analyze threat")
    with pytest.raises(PermissionError, match="blocked"):
        await groq.generate("Analyze threat")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        togg_cloud = await client.post("/sovereignty/toggle", json={"mode": "cloud"})
        assert togg_cloud.status_code == 200
        assert "gemini" in togg_cloud.json()["active_llm_backend"]
        assert "gemini" in triage_agent.provider.provider_name

        togg_local = await client.post("/sovereignty/toggle", json={"mode": "local"})
        assert togg_local.status_code == 200
        assert "deterministic-offline-rag" in togg_local.json()["active_llm_backend"]
        assert "deterministic-offline-rag" in triage_agent.provider.provider_name

        # When operator configures LOCAL_LLM_BACKEND=ollama, local toggle switches live to Ollama
        monkeypatch.setenv("LOCAL_LLM_BACKEND", "ollama")
        togg_ollama = await client.post("/sovereignty/toggle", json={"mode": "local"})
        assert togg_ollama.status_code == 200
        assert "ollama" in togg_ollama.json()["active_llm_backend"]
        assert "ollama" in triage_agent.provider.provider_name


@pytest.mark.asyncio
async def test_redaction_and_ask_context_sanitization():
    """Verify inline secret regexes work without breaking normal English prose."""
    scrubbed = redact_string(
        "Failed auth attempt with api_key=sk_test_1234567890 and key=AIzaSyDummyKey1234567890123456789012345"
    )
    assert "sk_test_1234567890" not in scrubbed
    assert "AIzaSyDummy" not in scrubbed
    assert "Failed auth attempt" in redact_string("Failed auth attempt on ssh")

    class CaptureProvider(LLMProvider):
        def __init__(self):
            self.captured_prompts: list[str] = []

        @property
        def provider_name(self) -> str:
            return "capture-mock"

        async def generate(self, prompt: str, system_prompt: str = "", format: str | None = None) -> str:
            self.captured_prompts.append(prompt)
            return "Grounded response citing [T1110.001]."

    mock_llm = CaptureProvider()
    from analyst.ask import AnalystAssistant

    assistant = AnalystAssistant(provider=mock_llm)
    await assistant.answer_question(
        question="Why did login fail?",
        recent_events=[],
        event_context={
            "type": "login_attempt",
            "details": {
                "source_ip": "198.51.100.9",
                "password_tried": "TopSecretPass!99",
                "token": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.sig",
            },
        },
    )
    assert len(mock_llm.captured_prompts) == 1
    assert "TopSecretPass!99" not in mock_llm.captured_prompts[0]
    assert "eyJhbGci" not in mock_llm.captured_prompts[0]


@pytest.mark.asyncio
async def test_triage_llm_unreachable_fallback():
    """If Ollama / external LLM fails to connect, triage falls back fast to deterministic RAG."""
    unreachable = OllamaProvider(base_url="http://127.0.0.1:59997", model="llama3.2", timeout=2.0)
    agent = TriageAgent(provider=unreachable)
    res = await agent.triage_event({
        "source": "honeypot",
        "severity": "high",
        "type": "brute_force_suspected",
        "details": {"source_ip": "198.51.100.3"},
    })
    assert "fallback" in res["provider"]
    assert res["mitre_technique"] == "T1110.001"
    assert len(res["narrative_bn"]) > 0


@pytest.mark.asyncio
async def test_docs_routes_escape_html_and_enforce_csp(setup_db):
    """Verify security headers (including CSP) and HTML escaping on docs endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with patch("api.app.routes.docs.read_doc_file", return_value="# Title\n<script>alert(1)</script>"):
            resp = await client.get("/security")
        assert resp.status_code == 200
        assert "<script>alert(1)</script>" not in resp.text
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in resp.text
        assert "content-security-policy" in resp.headers

        api_resp = await client.get("/healthz")
        assert api_resp.headers.get("content-security-policy") == "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"


def test_discovery_guard_blocks_metadata_ipv6_mapped_and_crlf():
    """Ensure SSRF guard rejects metadata, IPv4-mapped IPv6 bypasses, and CRLF payloads."""
    guard = TargetAllowlistGuard(allowed_targets=["127.0.0.1", "localhost", "10.0.0.0/8", "169.254.0.0/16"])
    assert guard.is_allowed("169.254.169.254") is False
    assert guard.is_allowed("::ffff:169.254.169.254") is False
    assert guard.is_allowed("metadata.google.internal") is False
    assert guard.is_allowed("127.0.0.1\r\nEvil-Header: injected") is False
    assert guard.is_allowed("http://127.0.0.1") is False


@pytest.mark.asyncio
async def test_concurrent_event_ingestion_and_incident_creation(setup_db):
    """Verify concurrent event ingestion and incident correlation handle race conditions safely."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        tasks = [
            client.post(
                "/events",
                json={
                    "source": "honeypot",
                    "severity": "high",
                    "type": f"concurrent_probe_{i}",
                    "details": {"source_ip": "198.51.100.111", "username_tried": f"u_{i}"},
                },
            )
            for i in range(10)
        ]
        responses = await asyncio.gather(*tasks)
        assert all(r.status_code == 201 for r in responses)

        # Concurrent GET /analyst/incidents calls should all succeed without IntegrityError
        inc_responses = await asyncio.gather(*[client.get("/analyst/incidents") for _ in range(5)])
        assert all(r.status_code == 200 for r in inc_responses)
        assert inc_responses[0].json()["total_incidents"] >= 1
