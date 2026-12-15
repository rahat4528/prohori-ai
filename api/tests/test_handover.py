"""
Tests for GET /audit/handover?hours=...&lang=en|bn (EN/BN Shift Handover Report)
Covers:
- Fail-closed auth (401 without key when PROHORI_API_KEY is set)
- Empty-period report renders cleanly with zero counts and valid audit chain
- Seeded events, blocked requests, incidents, and HITL approvals match exact DB counts & top IPs
- Bangla summary and printable text contain zero U+FFFD replacement characters
"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from api.app import database
from api.app.audit import AuditRecordModel
from api.app.db_models import BlockedIPRecord, EventRecord, IncidentRecord
from api.app.main import _recent_fingerprints, _recent_idempotency_keys, app


@pytest_asyncio.fixture
async def clean_handover_db():
    await database.init_db()
    _recent_fingerprints.clear()
    _recent_idempotency_keys.clear()
    yield
    _recent_fingerprints.clear()
    _recent_idempotency_keys.clear()
    async with database.AsyncSessionLocal() as db:
        for model in (AuditRecordModel, BlockedIPRecord, IncidentRecord, EventRecord):
            rows = (await db.execute(select(model))).scalars().all()
            for row in rows:
                await db.delete(row)
        await db.commit()


@pytest.mark.asyncio
async def test_handover_requires_auth_and_renders_empty_period(clean_handover_db, monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "handover-secret-key")
    headers = {"X-API-Key": "handover-secret-key"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        unauth = await client.get("/audit/handover?hours=12&lang=en")
        assert unauth.status_code == 401

        empty_en = await client.get("/audit/handover?hours=12&lang=en", headers=headers)
        assert empty_en.status_code == 200
        body = empty_en.json()
        assert body["is_empty"] is True
        assert body["events"]["total"] == 0
        assert body["events"]["blocked_requests"] == 0
        assert body["approvals"]["total"] == 0
        assert body["audit_chain"]["valid"] is True
        assert "Quiet shift" in body["summary"]

        empty_bn = await client.get("/audit/handover?hours=12&lang=bn", headers=headers)
        assert empty_bn.status_code == 200
        bn_body = empty_bn.json()
        assert "\ufffd" not in bn_body["summary_bn"]
        assert "\ufffd" not in bn_body["printable_text"]
        assert "শান্ত শিফট" in bn_body["summary"]


@pytest.mark.asyncio
async def test_handover_counts_match_seeded_data_and_bangla_is_clean(clean_handover_db, monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "handover-secret-key")
    headers = {"X-API-Key": "handover-secret-key"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 2 distinct high/critical events from 198.51.100.40 + 1 blocked_request from 198.51.100.41
        for payload in (
            {
                "source": "honeypot",
                "severity": "critical",
                "type": "jndi_injection",
                "details": {"source_ip": "198.51.100.40", "path": "/api/v1/auth/login"},
            },
            {
                "source": "honeypot",
                "severity": "high",
                "type": "brute_force_ssh",
                "details": {"source_ip": "198.51.100.40", "attempts": 12},
            },
            {
                "source": "ratelimiter",
                "severity": "medium",
                "type": "blocked_request",
                "details": {"source_ip": "198.51.100.41", "path": "/login", "escalation": "temp_block"},
            },
        ):
            res = await client.post("/events", headers=headers, json=payload)
            assert res.status_code == 201

        approve = await client.post(
            "/audit/approve",
            headers=headers,
            json={
                "action_id": "ACT-HO-01",
                "target": "198.51.100.40",
                "action_type": "FIREWALL_BLOCK_IP",
            },
        )
        assert approve.status_code == 200

        en_resp = await client.get("/audit/handover?hours=12&lang=en", headers=headers)
        assert en_resp.status_code == 200
        en = en_resp.json()
        assert en["is_empty"] is False
        assert en["events"]["total"] == 3
        assert en["events"]["blocked_requests"] == 1
        assert en["events"]["top_source_ips"][0] == {"ip": "198.51.100.40", "count": 2}
        assert en["approvals"]["total"] == 1
        assert en["approvals"]["recent"][0]["target"] == "198.51.100.40"
        assert en["audit_chain"]["valid"] is True

        bn_resp = await client.get("/audit/handover?hours=12&lang=bn", headers=headers)
        assert bn_resp.status_code == 200
        bn = bn_resp.json()
        assert "\ufffd" not in bn["summary_bn"]
        assert "\ufffd" not in bn["printable_text"]
        assert "198.51.100.40" in bn["printable_text"]
        assert "শিফট হ্যান্ডওভার" in bn["printable_text"]
