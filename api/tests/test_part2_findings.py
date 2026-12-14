"""
Part 2 Live-Test Findings Regression Suite
Covers remaining Part 2 fixes:
- §1.4: Event dedup fingerprint hashes distinguishing detail fields so unique attacks don't collapse
- §1.4 / audit chain: Concurrent POST /events burst maintains strictly linear valid SHA-256 chain
- §1.5 / §2.5: API ASGIBodySizeLimitMiddleware returns HTTP 413 for > MAX_API_BODY_BYTES bodies
- §1.9: POST /demo/reset clears events, incidents, blocked_ips & limiter denylist while preserving hash chain
- §2.6: Deception persistent disk spool reloads cleanly & /healthz across sensors exposes emit telemetry
- §7.1: database.redact_database_url() & Postgres->SQLite fallback log mask DB credentials
- §7.2 / §7.3: OllamaProvider sets trust_env=False, handles httpx.HTTPError, and get_llm_provider warns on unknown value
"""

import asyncio
import json
import logging

import pytest
import pytest_asyncio
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from analyst.providers import get_llm_provider
from analyst.providers.offline import DeterministicOfflineProvider
from analyst.providers.ollama import OllamaProvider
from api.app import database
from api.app.audit import AuditRecordModel
from api.app.db_models import BlockedIPRecord, EventRecord, IncidentRecord
from api.app.main import (
    ASGIBodySizeLimitMiddleware,
    _recent_fingerprints,
    _recent_idempotency_keys,
    app,
)
from sensors.ratelimiter.limiter import default_limiter


@pytest_asyncio.fixture
async def clean_part2_db():
    await database.init_db()
    _recent_fingerprints.clear()
    _recent_idempotency_keys.clear()
    default_limiter.reset()
    yield
    _recent_fingerprints.clear()
    _recent_idempotency_keys.clear()
    default_limiter.reset()
    async with database.AsyncSessionLocal() as db:
        for model in (AuditRecordModel, BlockedIPRecord, IncidentRecord, EventRecord):
            rows = (await db.execute(select(model))).scalars().all()
            for row in rows:
                await db.delete(row)
        await db.commit()


def _auth_headers(monkeypatch) -> dict[str, str]:
    monkeypatch.setenv("PROHORI_API_KEY", "test-part2-key")
    return {"X-API-Key": "test-part2-key"}


@pytest.mark.asyncio
async def test_part2_1_4_dedup_does_not_collapse_distinct_details_and_preserves_audit_chain(
    clean_part2_db, monkeypatch
):
    headers = _auth_headers(monkeypatch)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Three rapid events from the same source/ip/type with distinct distinguishing details
        responses = []
        for idx, cmd in enumerate(("whoami", "cat /etc/passwd", "uname -a"), start=1):
            resp = await client.post(
                "/events",
                headers=headers,
                json={
                    "source": "honeypot",
                    "severity": "high",
                    "type": "command_execution",
                    "details": {
                        "source_ip": "198.51.100.77",
                        "command": cmd,
                        "attempt_seq": idx,
                    },
                },
            )
            assert resp.status_code == 201
            responses.append(resp.json())

        distinct_ids = {r["id"] for r in responses}
        assert len(distinct_ids) == 3

        # Duplicate identical burst still deduplicates to existing event id
        dup = await client.post(
            "/events",
            headers=headers,
            json={
                "source": "honeypot",
                "severity": "high",
                "type": "command_execution",
                "details": {
                    "source_ip": "198.51.100.77",
                    "command": "whoami",
                    "attempt_seq": 1,
                },
            },
        )
        assert dup.status_code == 201
        assert dup.json()["id"] in distinct_ids

        # Concurrent POST /events burst maintains a valid hash-chained audit trail
        concurrent_resps = await asyncio.gather(
            *[
                client.post(
                    "/events",
                    headers=headers,
                    json={
                        "source": "honeypot",
                        "severity": "medium",
                        "type": "concurrent_probe",
                        "details": {"source_ip": f"198.51.100.{100 + i}", "probe": i},
                    },
                )
                for i in range(15)
            ]
        )
        assert all(r.status_code == 201 for r in concurrent_resps)

        verify_resp = await client.get("/audit/verify", headers=headers)
        assert verify_resp.status_code == 200
        assert verify_resp.json()["valid"] is True


@pytest.mark.asyncio
async def test_part2_1_5_api_body_size_limit_returns_413(clean_part2_db, monkeypatch):
    headers = _auth_headers(monkeypatch)
    # 1. Real app enforces default MAX_API_BODY_BYTES (~1 MB) via ASGI Content-Length guard
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        huge_payload = b'{"source":"honeypot","type":"x","severity":"low","details":{"blob":"' + (b"a" * 1_100_000) + b'"}}'
        resp = await client.post(
            "/events",
            headers={**headers, "Content-Type": "application/json"},
            content=huge_payload,
        )
        assert resp.status_code == 413
        assert resp.json()["error"] == "payload_too_large"

    # 2. Streaming / chunked body without Content-Length header also enforces max_bytes
    sub_app = FastAPI()

    @sub_app.post("/echo")
    async def echo(req: Request):
        body = await req.body()
        return {"len": len(body)}

    limited_app = ASGIBodySizeLimitMiddleware(sub_app, max_bytes=128)
    async with AsyncClient(transport=ASGITransport(app=limited_app), base_url="http://test") as limited_client:
        ok_resp = await limited_client.post("/echo", content=b"small")
        assert ok_resp.status_code == 200

        async def _chunked_stream():
            yield b"a" * 80
            yield b"b" * 80

        oversized_stream = await limited_client.post("/echo", content=_chunked_stream())
        assert oversized_stream.status_code == 413


@pytest.mark.asyncio
async def test_part2_1_9_demo_reset_clears_blocked_ips_and_preserves_audit_chain(clean_part2_db, monkeypatch):
    headers = _auth_headers(monkeypatch)
    target_ip = "198.51.100.222"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Ingest event and add an active blocked IP row + in-memory limiter block
        ev_resp = await client.post(
            "/events",
            headers=headers,
            json={
                "source": "honeypot",
                "severity": "critical",
                "type": "brute_force_ssh",
                "details": {"source_ip": target_ip, "target_port": 22},
            },
        )
        assert ev_resp.status_code == 201

        approve_resp = await client.post(
            "/audit/approve",
            headers=headers,
            json={
                "action_id": "act-reset-check",
                "action_type": "FIREWALL_BLOCK_IP",
                "target": target_ip,
            },
        )
        assert approve_resp.status_code == 200
        assert target_ip in default_limiter.denylist

        reset_resp = await client.post("/demo/reset", headers=headers)
        assert reset_resp.status_code == 200
        body = reset_resp.json()
        assert body["status"] == "ok"
        assert body["cleared_events"] >= 1
        assert body["cleared_blocked_ips"] >= 1
        assert body["audit_preserved"] is True
        assert target_ip not in default_limiter.denylist

        verify_resp = await client.get("/audit/verify", headers=headers)
        assert verify_resp.status_code == 200
        assert verify_resp.json()["valid"] is True

    async with database.AsyncSessionLocal() as db:
        blk_count = (await db.execute(select(func.count()).select_from(BlockedIPRecord))).scalar_one()
        ev_count = (await db.execute(select(func.count()).select_from(EventRecord))).scalar_one()
        assert blk_count == 0
        assert ev_count == 0


@pytest.mark.asyncio
async def test_part2_2_6_sensor_spool_persistence_and_healthz_emit_telemetry(tmp_path, monkeypatch):
    from sensors.deception import main as dec_main
    from sensors.discovery import main as disc_main

    spool_file = tmp_path / "deception_spool.json"
    orig_queue_path = dec_main._QUEUE_FILE_PATH
    try:
        dec_main._QUEUE_FILE_PATH = spool_file
        dec_main._FAILED_EVENT_QUEUE.clear()

        sample_event = {
            "source": "honeypot",
            "severity": "high",
            "type": "trap_probe",
            "details": {"source_ip": "198.51.100.88", "path": "/.env"},
        }
        dec_main._FAILED_EVENT_QUEUE.append(sample_event)
        dec_main._persist_queue_to_spool()
        assert spool_file.exists()
        assert json.loads(spool_file.read_text(encoding="utf-8")) == [sample_event]

        # Clear in-memory queue and confirm _load_spool_into_queue() recovers persisted item
        dec_main._FAILED_EVENT_QUEUE.clear()
        dec_main._load_spool_into_queue()
        assert len(dec_main._FAILED_EVENT_QUEUE) == 1
        assert dec_main._FAILED_EVENT_QUEUE[0]["type"] == "trap_probe"

        async with AsyncClient(transport=ASGITransport(app=dec_main.app), base_url="http://test") as dec_client:
            h_dec = (await dec_client.get("/healthz")).json()
            assert "last_emit_status" in h_dec
            assert "last_emit_at" in h_dec
            assert "last_emit_error" in h_dec
            assert h_dec["queued_events"] == 1

        async with AsyncClient(transport=ASGITransport(app=disc_main.app), base_url="http://test") as disc_client:
            h_disc = (await disc_client.get("/healthz")).json()
            assert "last_emit_status" in h_disc
            assert "last_emit_at" in h_disc
            assert "last_emit_error" in h_disc
            assert "queued_events" in h_disc
    finally:
        dec_main._FAILED_EVENT_QUEUE.clear()
        dec_main._QUEUE_FILE_PATH = orig_queue_path


@pytest.mark.asyncio
async def test_part2_7_1_database_url_redaction_and_fallback_log_hides_password(monkeypatch, caplog):
    secret_url = "postgresql+asyncpg://prohori_admin:S3cr3tPass!@db.example.internal:5432/prohori_prod"
    redacted = database.redact_database_url(secret_url)
    assert "S3cr3tPass!" not in redacted
    assert "db.example.internal" in redacted

    orig_engine = database.engine
    orig_sessionmaker = database.AsyncSessionLocal
    orig_db_url = database.settings.DATABASE_URL

    class _FailConn:
        async def __aenter__(self):
            raise ConnectionRefusedError("postgres connection refused")

        async def __aexit__(self, *args):
            return False

    class _FailEngine:
        def begin(self):
            return _FailConn()

    try:
        monkeypatch.setattr(database.settings, "DATABASE_URL", secret_url)
        monkeypatch.setattr(database, "engine", _FailEngine())
        with caplog.at_level(logging.WARNING, logger="prohori.db"):
            await database.init_db()
        assert "S3cr3tPass!" not in caplog.text
        assert "PostgreSQL unreachable" in caplog.text
    finally:
        database.engine = orig_engine
        database.AsyncSessionLocal = orig_sessionmaker
        database.settings.DATABASE_URL = orig_db_url


@pytest.mark.asyncio
async def test_part2_7_2_and_7_3_ollama_ignores_proxy_env_and_unknown_provider_warns(monkeypatch, caplog):
    # Invalid HTTP_PROXY/HTTPS_PROXY must not crash OllamaProvider (trust_env=False)
    monkeypatch.setenv("HTTP_PROXY", "http://[invalid proxy url")
    monkeypatch.setenv("HTTPS_PROXY", "http://[invalid proxy url")
    provider = OllamaProvider(base_url="http://127.0.0.1:19999", model="llama3.2", timeout=0.3)

    with pytest.raises(ConnectionError, match="Ollama unreachable"):
        await provider.generate("test prompt")

    # Malformed explicit Ollama base_url wraps httpx.InvalidURL into ConnectionError cleanly
    bad_provider = OllamaProvider(base_url="not a valid url", model="llama3.2", timeout=0.3)
    with pytest.raises(ConnectionError, match="Ollama unreachable"):
        await bad_provider.generate("test prompt")

    # Unknown LLM_PROVIDER warns and falls back to DeterministicOfflineProvider
    monkeypatch.setenv("LLM_PROVIDER", "nonexistent_engine_xyz")
    with caplog.at_level(logging.WARNING, logger="analyst.providers"):
        fallback = get_llm_provider()
    assert isinstance(fallback, DeterministicOfflineProvider)
    assert any("nonexistent_engine_xyz" in rec.message for rec in caplog.records)
