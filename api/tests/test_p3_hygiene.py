"""
P3 Hygiene, Schema, Dead-Code & Tooling Regression Suite
"""

import pathlib

import pytest
from httpx import ASGITransport, AsyncClient

from analyst.agents.triage import TriageVerdictSchema
from api.app import main as api_main
from sensors.ratelimiter.limiter import SlidingWindowRateLimiter


def test_p3_2_dead_files_removed_and_requirements_split():
    dead_paths = [
        "web/src/components/AskAnalyst.tsx",
        "web/src/components/EventFeed.tsx",
        "web/src/components/IncidentTimeline.tsx",
        "web/src/components/TopCounters.tsx",
        "knowledge/ingest.py",
        "run_dev.bat",
        "scripts/run_all.ps1",
    ]
    for path in dead_paths:
        assert not pathlib.Path(path).exists(), f"Dead file should be removed: {path}"

    prod_reqs = pathlib.Path("requirements.txt").read_text(encoding="utf-8")
    for dev_only in ("pytest", "ruff", "mypy", "pip-audit", "python-pptx", "pgvector", "psycopg2-binary"):
        assert dev_only not in prod_reqs, f"Dev/unused dep '{dev_only}' should not be in runtime requirements.txt"

    dev_reqs = pathlib.Path("requirements-dev.txt").read_text(encoding="utf-8")
    assert "pytest" in dev_reqs and "ruff" in dev_reqs and "mypy" in dev_reqs


def test_p3_3_triage_verdict_schema_validates_bounds():
    ok = TriageVerdictSchema(severity="high", confidence=0.82, mitre_technique="T1110.001")
    assert ok.confidence == 0.82
    with pytest.raises(ValueError):
        TriageVerdictSchema(confidence=1.5)


@pytest.mark.asyncio
async def test_p3_2_ingest_max_events_per_min_enforced(monkeypatch):
    strict_limiter = SlidingWindowRateLimiter(window_seconds=60, max_requests=2, temp_block_seconds=5)
    monkeypatch.setattr(api_main, "_ingest_limiter", strict_limiter)
    await api_main.init_db()

    transport = ASGITransport(app=api_main.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for idx in range(2):
            r = await client.post(
                "/events",
                json={
                    "source": "honeypot",
                    "severity": "low",
                    "type": f"cap_ok_{idx}",
                    "details": {"source_ip": "198.51.100.71"},
                },
            )
            assert r.status_code == 201
        r_blocked = await client.post(
            "/events",
            json={
                "source": "honeypot",
                "severity": "low",
                "type": "cap_blocked",
                "details": {"source_ip": "198.51.100.71"},
            },
        )
        assert r_blocked.status_code == 429
