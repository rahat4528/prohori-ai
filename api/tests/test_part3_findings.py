"""
Part 3 Re-Check Regression Suite
Covers genuine remaining gaps caught on 7652b4b:
- §2.3: Non-secret honeypot password metadata keys survive redaction while secret password values stay redacted
- §4: Rapid blocked_request events from same IP/path/escalation deduplicate despite changing count/retry_after
"""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from analyst.redaction import redact_data
from api.app import database
from api.app.audit import AuditRecordModel
from api.app.db_models import BlockedIPRecord, EventRecord, IncidentRecord
from api.app.main import _recent_fingerprints, _recent_idempotency_keys, app


def test_part3_2_3_password_metadata_preserved_while_secrets_redacted():
    sample = {
        "source_ip": "198.51.100.44",
        "username_tried": "admin",
        "password_tried": "Hunter2!Secret",
        "attempted_password": "AnotherSecretPassword",
        "password_length": 14,
        "password_classes": ["upper", "lower", "digit", "symbol"],
        "password_is_common": False,
        "password_fingerprint": "ab12cd34ef56",
    }
    scrubbed = redact_data(sample)
    assert scrubbed["password_tried"] == "[REDACTED_CREDENTIAL]"
    assert scrubbed["attempted_password"] == "[REDACTED_CREDENTIAL]"
    assert scrubbed["password_length"] == 14
    assert scrubbed["password_classes"] == ["upper", "lower", "digit", "symbol"]
    assert scrubbed["password_is_common"] is False
    assert scrubbed["password_fingerprint"] == "ab12cd34ef56"


@pytest.mark.asyncio
async def test_part3_4_blocked_request_burst_deduplicates_across_count_and_retry_after(monkeypatch):
    await database.init_db()
    _recent_fingerprints.clear()
    _recent_idempotency_keys.clear()
    monkeypatch.setenv("PROHORI_API_KEY", "test-part3-key")
    headers = {"X-API-Key": "test-part3-key"}

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            ids: set[str] = set()
            for count, retry_after in ((11, 10), (12, 9), (13, 8)):
                resp = await client.post(
                    "/events",
                    headers=headers,
                    json={
                        "source": "ratelimiter",
                        "severity": "medium",
                        "type": "blocked_request",
                        "details": {
                            "source_ip": "198.51.100.99",
                            "path": "/api/login",
                            "window": 10,
                            "count": count,
                            "limit": 10,
                            "escalation": "temp_block",
                            "retry_after": retry_after,
                        },
                    },
                )
                assert resp.status_code == 201
                ids.add(resp.json()["id"])

            assert len(ids) == 1
    finally:
        _recent_fingerprints.clear()
        _recent_idempotency_keys.clear()
        async with database.AsyncSessionLocal() as db:
            for model in (AuditRecordModel, BlockedIPRecord, IncidentRecord, EventRecord):
                rows = (await db.execute(select(model))).scalars().all()
                for row in rows:
                    await db.delete(row)
            await db.commit()
