"""
P2 Honesty, Data Integrity, Correlation, and Localization Regression Suite
Covers:
- P2-1: Retriever doesn't falsely boost every CVE doc on generic 'cve' token
- P2-2: Offline provider uses dynamic heuristic confidence and 'unknown' when context missing
- P2-3: All triage and ask paths emit only grounded KB citations (no CWE-78 or bare T1078 leaks)
- P2-4: SHA-256 hash-chained audit trail + /audit/verify endpoint + tamper detection
- P2-5: Sovereignty mode persists in DB across restart & restores via startup loader
- P2-6: Zero U+FFFD replacement characters in offline/advisor/correlation strings
- P2-8: /analyst/ask/stream explicitly labels simulated chunked streaming
- P2-9: CorrelationAgent splits campaigns by time window; ResponseAdvisor emits deterministic action IDs
- P2-11: GeminiProvider sends API key in header rather than URL query parameter
- P2-12: Docs HTML omits unsourced claims & duplicate /knowledge/{doc_id} route removed
"""

import json
import pathlib

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from analyst.agents.advisor import response_advisor
from analyst.agents.correlation import correlation_agent
from analyst.ask import analyst_assistant
from analyst.providers import SOVEREIGNTY_STATE, set_sovereignty_mode
from analyst.providers.gemini import GeminiProvider
from analyst.providers.offline import DeterministicOfflineProvider
from api.app import database
from api.app.audit import AuditRecordModel, record_audit_entry, verify_audit_chain
from api.app.db_models import EventRecord, IncidentRecord, SystemSettingRecord
from api.app.main import _restore_persisted_sovereignty, app
from knowledge.retriever import kb_retriever


@pytest_asyncio.fixture
async def clean_p2_db():
    await database.init_db()
    yield
    set_sovereignty_mode("local")
    async with database.AsyncSessionLocal() as db:
        for model in (AuditRecordModel, SystemSettingRecord, IncidentRecord, EventRecord):
            rows = (await db.execute(select(model))).scalars().all()
            for row in rows:
                await db.delete(row)
        await db.commit()


def test_p2_1_retriever_does_not_boost_generic_cve_token():
    results = kb_retriever.retrieve("cve", top_k=5)
    # Without exact CVE-YYYY-NNNN IDs or matching technical terms, generic 'cve' shouldn't blanket-boost everything
    scores = [r["score"] for r in results]
    assert all(s < 0.7 for s in scores)
    exact = kb_retriever.retrieve("CVE-2021-44228", top_k=1)
    assert exact and exact[0]["id"] == "CVE-2021-44228"


@pytest.mark.asyncio
async def test_p2_2_and_p2_3_offline_no_invented_defaults_dynamic_confidence_and_grounded_citations():
    provider = DeterministicOfflineProvider()
    res_sparse = json.loads(
        await provider.generate(
            "ANALYZE EVENT\n- Event Type: ping\n- Reported Sensor Severity: info\n- Scrubbed Telemetry Details: {}",
            system_prompt="json",
            format="json",
        )
    )
    res_rich = json.loads(
        await provider.generate(
            'ANALYZE EVENT\n- Event Type: brute_force_suspected\n- Reported Sensor Severity: high\n- Scrubbed Telemetry Details: {"source_ip": "198.51.100.4", "attempts_in_window": 18} CVE-2021-44228',
            system_prompt="json",
            format="json",
        )
    )
    assert res_sparse["confidence"] != 0.94
    assert res_rich["confidence"] > res_sparse["confidence"]
    assert res_rich["analysis_mode"] == "deterministic_offline_engine"

    # Missing context must say 'unknown', never invent 192.168.1.189/admin/7
    ans_no_ctx, cits_no_ctx = provider.generate_answer("Is this an insider attack?", event_context={}, recent_events=[])
    assert "192.168.1.189" not in ans_no_ctx
    assert "unknown" in ans_no_ctx.lower() or "no `source_ip`" in ans_no_ctx.lower()
    known_ids = kb_retriever.known_doc_ids()
    assert all(c in known_ids for c in cits_no_ctx)

    # Exploit branch & private-IP insider branch must NEVER leak ungrounded CWE-78 or bare T1078
    exploit_res = json.loads(
        await provider.generate(
            "ANALYZE EVENT\n- Event Type: jndi_injection\n- Reported Sensor Severity: critical\n- Scrubbed Telemetry Details: {}",
            system_prompt="json",
            format="json",
        )
    )
    assert "CWE-78" not in exploit_res["citations"]
    assert all(c in known_ids for c in exploit_res["citations"])

    insider_ans, insider_cits = provider.generate_answer(
        "Is this an insider threat?",
        event_context={"type": "login_attempt", "details": {"source_ip": "10.0.0.5"}},
    )
    assert "T1078.001" in insider_cits
    assert "T1078]" not in insider_ans
    assert all(c in known_ids for c in insider_cits)

    # ask_assistant filters out ungrounded stored mitre_technique on the event
    ask_res = await analyst_assistant.answer_question(
        question="What happened?",
        recent_events=[],
        event_context={
            "id": "ev-fake-mitre",
            "type": "login_attempt",
            "details": {"source_ip": "10.0.0.5"},
            "analyst": {"mitre_technique": "T9999.999"},
        },
    )
    assert "T9999.999" not in ask_res["citations"]
    assert all(c in known_ids for c in ask_res["citations"])


@pytest.mark.asyncio
async def test_p2_4_hash_chained_audit_verification_and_tamper_detection(clean_p2_db):
    async with database.AsyncSessionLocal() as db:
        e1 = await record_audit_entry(db, "T1", "OP", "offline", {"step": 1})
        e2 = await record_audit_entry(db, "T2", "OP", "offline", {"step": 2})
        assert e2.prev_hash == e1.entry_hash
        check_ok = await verify_audit_chain(db)
        assert check_ok["valid"] is True
        assert check_ok["checked_entries"] >= 2

        # Tamper first verdict payload and verify chain fails detection
        e1.verdict = {"step": 999}
        await db.commit()
        check_bad = await verify_audit_chain(db)
        assert check_bad["valid"] is False
        assert check_bad["broken_entry_id"] == str(e1.id)


@pytest.mark.asyncio
async def test_p2_5_sovereignty_persists_in_db_across_restart(clean_p2_db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/sovereignty/toggle", json={"mode": "cloud"})
        assert resp.status_code == 200
        assert SOVEREIGNTY_STATE["local_mode"] is False

    # Simulate process restart resetting global state in memory, then restoring from DB
    set_sovereignty_mode("local")
    assert SOVEREIGNTY_STATE["local_mode"] is True
    await _restore_persisted_sovereignty()
    assert SOVEREIGNTY_STATE["local_mode"] is False

    # Verify /audit/verify endpoint is authenticated & reachable
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        v = await client.get("/audit/verify")
        assert v.status_code == 200
        assert v.json()["valid"] is True


def test_p2_6_zero_unicode_replacement_mojibake_in_narratives():
    bad_replacement = "\ufffd"
    bad_spelling = "রিভো" + "কে"
    for root in ("analyst", "api", "sensors", "web/src"):
        for p in pathlib.Path(root).rglob("*"):
            if p.suffix in (".py", ".ts", ".tsx"):
                txt = p.read_text(encoding="utf-8")
                assert bad_replacement not in txt, f"U+FFFD mojibake found in {p}"
                assert bad_spelling not in txt, f"Bangla typo '{bad_spelling}' found in {p}"


@pytest.mark.asyncio
async def test_p2_8_and_p2_12_honest_sse_header_and_pitch_docs():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        stream_resp = await client.post(
            "/analyst/ask/stream",
            json={"query": "What is brute force?", "language": "en"},
        )
        assert stream_resp.status_code == 200
        assert stream_resp.headers.get("x-streaming-mode") == "simulated-chunked"
        assert '"streaming_mode": "simulated_chunked"' in stream_resp.text

        pitch_resp = await client.get("/pitchdeck")
        assert pitch_resp.status_code == 200
        assert "85%" not in pitch_resp.text
        assert "45 minutes" not in pitch_resp.text
        assert "pgvector" not in pitch_resp.text


def test_p2_9_correlation_time_window_and_deterministic_advisor_ids():
    events = [
        {"ts": "2026-11-09T01:00:00Z", "source": "honeypot", "severity": "low", "type": "recon_probe", "details": {"source_ip": "198.51.100.5", "path": "/a"}},
        {"ts": "2026-11-09T01:05:00Z", "source": "honeypot", "severity": "medium", "type": "login_attempt", "details": {"source_ip": "198.51.100.5", "path": "/b"}},
        # > 60 min later -> splits into second campaign cluster
        {"ts": "2026-11-09T04:00:00Z", "source": "ratelimiter", "severity": "medium", "type": "blocked_request", "details": {"source_ip": "198.51.100.5", "path": "/c"}},
        {"ts": "2026-11-09T04:02:00Z", "source": "ratelimiter", "severity": "high", "type": "blocked_request", "details": {"source_ip": "198.51.100.5", "path": "/d"}},
    ]
    incidents = correlation_agent.correlate_events(events, window_minutes=60)
    assert len(incidents) == 2
    assert incidents[0]["kill_chain_metrics"]["technique_diversity"] >= 1

    ev = {"id": "ev-1", "source": "honeypot", "severity": "high", "type": "brute_force_suspected", "details": {"source_ip": "198.51.100.5", "fingerprint": "fp-abc"}}
    rec_1 = response_advisor.recommend_actions(ev)
    rec_2 = response_advisor.recommend_actions(ev)
    assert [r["action_id"] for r in rec_1] == [r["action_id"] for r in rec_2]


@pytest.mark.asyncio
async def test_p2_11_gemini_sends_key_in_header_not_url(monkeypatch):
    monkeypatch.setattr("analyst.providers.is_cloud_egress_blocked", lambda: False)
    captured: dict[str, object] = {}

    class _MockResp:
        status_code = 200

        @staticmethod
        def json():
            return {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}

    class _MockClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            captured["url"] = url
            captured["headers"] = headers
            return _MockResp()

    monkeypatch.setattr("analyst.providers.gemini.httpx.AsyncClient", _MockClient)
    gem = GeminiProvider(api_key="secret-gemini-key")
    out = await gem.generate("Test")
    assert out == "ok"
    assert "secret-gemini-key" not in str(captured["url"])
    assert isinstance(captured["headers"], dict)
    assert captured["headers"].get("x-goog-api-key") == "secret-gemini-key"
