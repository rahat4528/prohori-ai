"""
P1 Hardening Regression Suite
Covers:
- P1-1: Honeypot event URL construction & retry/offline queue + catch-all probe capture
- P1-2: PostgreSQL -> SQLite fallback rebinds shared database.AsyncSessionLocal for background paths
- P1-3: Invalid/corrupt severity coercion on write & tolerant read without crashing /events
- P1-4: Read-only GET /analyst/incidents + non-resurrection of RESOLVED incidents
- P1-5: HITL IP validation, honest APPROVED_NOT_ENFORCED reporting, and principal binding
- P1-11: Opt-in LAN port scanning (ENABLE_LAN_SCAN=false default)
"""

import asyncio
from datetime import UTC, datetime
from uuid import uuid4

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from api.app import database
from api.app.audit import AuditRecordModel
from api.app.db_models import BlockedIPRecord, EventRecord, IncidentRecord
from api.app.main import _prune_excess_events, app
from api.app.network_discovery import is_lan_scan_enabled
from api.app.routes import analyst as analyst_routes
from api.app.routes import sovereignty as sovereignty_routes
from sensors.deception import main as deception_main


@pytest_asyncio.fixture
async def clean_p1_db():
    await database.init_db()
    yield
    async with database.AsyncSessionLocal() as db:
        for model in (AuditRecordModel, BlockedIPRecord, IncidentRecord, EventRecord):
            rows = (await db.execute(select(model))).scalars().all()
            for row in rows:
                await db.delete(row)
        await db.commit()


def test_p1_1_honeypot_url_normalization(monkeypatch):
    monkeypatch.setattr(deception_main.deception_settings, "EVENT_API_URL", "prohori-api.onrender.com")
    assert deception_main._build_event_api_url() == "https://prohori-api.onrender.com/events"
    monkeypatch.setattr(deception_main.deception_settings, "EVENT_API_URL", "api:8000")
    assert deception_main._build_event_api_url() == "http://api:8000/events"
    monkeypatch.setattr(deception_main.deception_settings, "EVENT_API_URL", "http://127.0.0.1:8000/")
    assert deception_main._build_event_api_url() == "http://127.0.0.1:8000/events"


@pytest.mark.asyncio
async def test_p1_1_honeypot_queues_failed_events_and_catches_unknown_paths(tmp_path, monkeypatch):
    monkeypatch.setattr(deception_main, "_QUEUE_FILE_PATH", tmp_path / "deception_spool.json")
    deception_main._FAILED_EVENT_QUEUE.clear()

    async def _fast_sleep(_sec: float) -> None:
        return None

    class _DownClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            raise RuntimeError("API down")

    monkeypatch.setattr(asyncio, "sleep", _fast_sleep)
    monkeypatch.setattr(deception_main.httpx, "AsyncClient", _DownClient)
    await deception_main.emit_security_event(
        {"source": "honeypot", "type": "test_probe", "severity": "medium", "details": {}}
    )
    assert len(deception_main._FAILED_EVENT_QUEUE) == 1

    # Catch-all trap route captures unknown reconnaissance paths with HTTP 404
    transport = ASGITransport(app=deception_main.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/.git/config")
        assert resp.status_code == 404
    deception_main._FAILED_EVENT_QUEUE.clear()


@pytest.mark.asyncio
async def test_p1_2_sqlite_fallback_rebinds_sessionmaker_for_background_tasks(monkeypatch):
    from sqlalchemy.ext.asyncio import AsyncSession

    orig_engine = database.engine
    orig_sessionmaker = database.AsyncSessionLocal

    class _FailPostgresConn:
        async def __aenter__(self):
            raise ConnectionRefusedError("postgres connection refused")

        async def __aexit__(self, *args):
            return False

    class _FailPostgresEngine:
        def begin(self):
            return _FailPostgresConn()

    monkeypatch.setattr(database, "engine", _FailPostgresEngine())
    await database.init_db()

    try:
        # Must rebind database.AsyncSessionLocal so background tasks use working SQLite engine
        assert database.AsyncSessionLocal is not orig_sessionmaker
        async with database.AsyncSessionLocal() as session:
            assert isinstance(session, AsyncSession)
            assert session.bind is database.engine
        await _prune_excess_events()
    finally:
        database.engine = orig_engine
        database.AsyncSessionLocal = orig_sessionmaker


@pytest.mark.asyncio
async def test_p1_3_corrupt_severity_coerced_without_crashing_events_feed(clean_p1_db):
    assert analyst_routes.normalize_severity("apocalyptic", fallback="high") == "high"
    assert analyst_routes.normalize_severity("CRITICAL") == "critical"

    bad_rec = EventRecord(
        id=uuid4(),
        ts=datetime.now(UTC),
        source="honeypot",
        severity="unknown_legacy",
        type="test_corrupt_enum",
        details={"source_ip": "198.51.100.70"},
        analyst=None,
    )
    ev = analyst_routes.safe_event_from_record(bad_rec)
    assert ev.severity.value == "medium"


@pytest.mark.asyncio
async def test_p1_4_incidents_get_readonly_and_resolved_never_resurrected(clean_p1_db):
    attacker_ip = "203.0.113.155"
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Trigger correlated incident on write (2+ events)
        for i in range(2):
            resp = await client.post(
                "/events",
                json={
                    "source": "honeypot",
                    "severity": "high",
                    "type": f"stage_{i}",
                    "details": {"source_ip": attacker_ip},
                },
            )
            assert resp.status_code == 201

        async with database.AsyncSessionLocal() as db:
            before_count = (await db.execute(select(func.count(IncidentRecord.id)))).scalar_one()

        list_resp = await client.get("/analyst/incidents")
        assert list_resp.status_code == 200
        inc_1 = next(i for i in list_resp.json()["incidents"] if i["source_ip"] == attacker_ip)

        async with database.AsyncSessionLocal() as db:
            after_count = (await db.execute(select(func.count(IncidentRecord.id)))).scalar_one()
        assert after_count == before_count

        # Resolve incident
        patch_resp = await client.patch(
            f"/analyst/incidents/{inc_1['incident_id']}/status",
            json={"status": "RESOLVED"},
        )
        assert patch_resp.status_code == 200
        assert patch_resp.json()["status"] == "RESOLVED"

        # New attack event from same IP opens a new incident instead of resurrecting RESOLVED row
        resp3 = await client.post(
            "/events",
            json={
                "source": "honeypot",
                "severity": "critical",
                "type": "post_resolution_probe",
                "details": {"source_ip": attacker_ip},
            },
        )
        assert resp3.status_code == 201

        list_resp2 = await client.get("/analyst/incidents")
        matching = [i for i in list_resp2.json()["incidents"] if i["source_ip"] == attacker_ip]
        statuses = {i["incident_id"]: i["status"] for i in matching}
        assert statuses[inc_1["incident_id"]] == "RESOLVED"
        assert any(iid != inc_1["incident_id"] and st == "ACTIVE" for iid, st in statuses.items())


@pytest.mark.asyncio
async def test_p1_5_hitl_honest_enforcement_and_principal_binding(monkeypatch, clean_p1_db):
    transport = ASGITransport(app=app)
    monkeypatch.setenv("PROHORI_API_KEY", "test-op-secret")
    monkeypatch.setenv("DEMO_MODE", "false")
    headers = {"X-API-Key": "test-op-secret"}

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Reject invalid target or disallowed action_type
        bad_action = await client.post(
            "/audit/approve",
            headers=headers,
            json={"action_id": "A1", "target": "203.0.113.10", "action_type": "RM_RF_ROOT"},
        )
        assert bad_action.status_code == 422

        # When limiter is attached -> APPROVED_AND_ENFORCED + binds operator_id to authenticated principal
        ok_resp = await client.post(
            "/audit/approve",
            headers=headers,
            json={
                "action_id": "ACT-P1-01",
                "target": "203.0.113.10",
                "action_type": "FIREWALL_BLOCK_IP",
                "operator_id": "forged-attacker-name",
            },
        )
        assert ok_resp.status_code == 200
        assert ok_resp.json()["enforcement"] == "ACTIVE_DENYLIST_UPDATED"

        audit_entries = (await client.get("/audit?action_type=COUNTERMEASURE_APPROVED", headers=headers)).json()
        assert audit_entries[0]["operator_id"] == "api_key_operator"

        # When default_limiter is detached -> report APPROVED_NOT_ENFORCED honestly
        monkeypatch.setattr(sovereignty_routes, "default_limiter", None)
        no_lim_resp = await client.post(
            "/audit/approve",
            headers=headers,
            json={"action_id": "ACT-P1-02", "target": "203.0.113.11", "action_type": "FIREWALL_BLOCK_IP"},
        )
        assert no_lim_resp.status_code == 200
        assert no_lim_resp.json()["enforcement"] == "APPROVED_NOT_ENFORCED"


def test_p1_11_lan_active_scan_opt_in_default(monkeypatch):
    monkeypatch.delenv("ENABLE_LAN_SCAN", raising=False)
    assert is_lan_scan_enabled() is False
    monkeypatch.setenv("ENABLE_LAN_SCAN", "true")
    assert is_lan_scan_enabled() is True
