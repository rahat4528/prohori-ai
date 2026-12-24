"""
Final Verification Report Regression Suite
Covers every fix from the Final Verification Report against 748e802:
- 1.1: Launcher scripts (run.ps1 / start.sh) propagate PROHORI_API_KEY to child processes
- 1.4: HITL /audit/approve rejects non-IP targets with HTTP 422 for IP-targeted actions
- 1.5: Authenticated operator traffic (X-API-Key / session cookie) is exempt from API edge throttle
- 1.6: Deception spool supports queue-only background flush (emit_security_event(None))
- 1.8: Idempotency-Key reused with different payload returns HTTP 409; Postgres fallback writes to data/prohori.db
- §2: Semantic offline citations map DoS->T1499.002 and heartbeat->no ATT&CK technique
"""

import json
import logging
import subprocess
import sys
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from analyst.providers.offline import DeterministicOfflineProvider
from api.app import database
from api.app.audit import AuditRecordModel
from api.app.auth import create_session_token, is_authenticated_request
from api.app.db_models import BlockedIPRecord, EventRecord, IncidentRecord
from api.app.main import _recent_fingerprints, _recent_idempotency_keys, app
from sensors.ratelimiter.limiter import SlidingWindowRateLimiter
from sensors.ratelimiter.middleware import RateLimitMiddleware


@pytest_asyncio.fixture
async def clean_final_db():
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


def test_1_1_launchers_export_prohori_api_key_to_children():
    root = Path(__file__).resolve().parents[2]
    run_ps1 = (root / "run.ps1").read_text(encoding="utf-8")
    start_sh = (root / "start.sh").read_text(encoding="utf-8")
    assert 'Set-Item "Env:$key" $value' in run_ps1
    assert "Test-PlaceholderKey" in run_ps1
    assert "($maj -eq 22 -and $min -ge 12)" in run_ps1
    assert "export %s=%s" in start_sh
    assert "PROHORI_API_KEY" in start_sh
    assert "kill_tree()" in start_sh
    assert "exec ./node_modules/.bin/vite" in start_sh
    assert "(M===22 && m>=12)" in start_sh


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell 5.1 launcher verification")
def test_1_1_windows_powershell_ast_and_placeholder_guard():
    root = Path(__file__).resolve().parents[2]
    ps_script = f"""
$ErrorActionPreference = 'Stop'
$tokens = $null
$errors = $null
$ast = [System.Management.Automation.Language.Parser]::ParseFile('{str(root / "run.ps1").replace("'", "''")}', [ref]$tokens, [ref]$errors)
if ($errors.Count -gt 0) {{
    $errors | ForEach-Object {{ Write-Error $_.Message }}
    exit 1
}}
# Dot-source just the helper functions from AST without running top-level launcher flow
foreach ($fnName in @('Test-PlaceholderKey', 'New-HexSecret')) {{
    $fnAst = $ast.FindAll({{ param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $fnName }}, $true) | Select-Object -First 1
    if (-not $fnAst) {{ throw "Missing function $fnName" }}
    Invoke-Expression $fnAst.Extent.Text
}}
if (-not (Test-PlaceholderKey '')) {{ throw 'empty should be placeholder' }}
if (-not (Test-PlaceholderKey 'CHANGE_ME_GENERATE_RANDOM_KEY')) {{ throw 'CHANGE_ME should be placeholder' }}
if (-not (Test-PlaceholderKey '<insert-key>')) {{ throw '<tag> should be placeholder' }}
if (Test-PlaceholderKey 'a1b2c3d4e5f6a1b2c3d4e5f6') {{ throw 'hex key should not be placeholder' }}
$gen = New-HexSecret -ByteCount 24
if ($gen.Length -ne 48 -or (Test-PlaceholderKey $gen)) {{ throw "bad secret: $gen" }}
Write-Output 'AST_AND_HELPERS_OK'
"""
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert res.returncode == 0, f"stderr={res.stderr} stdout={res.stdout}"
    assert "AST_AND_HELPERS_OK" in res.stdout


def test_1_1_node_gate_matches_vite_8_engines():
    script = """
const ok = v => {
  const [M, m] = v.replace(/^v/, '').split('.').map(Number);
  return (M === 20 && m >= 19) || (M === 22 && m >= 12) || M >= 23;
};
for (const bad of ['v18.20.4', 'v20.18.9', 'v21.7.3', 'v22.0.0', 'v22.11.0']) {
  if (ok(bad)) throw new Error('Expected reject: ' + bad);
}
for (const good of ['v20.19.0', 'v22.12.0', 'v22.21.1', 'v23.0.0', 'v24.19.0']) {
  if (!ok(good)) throw new Error('Expected accept: ' + good);
}
"""
    res = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=15, check=False)
    assert res.returncode == 0, f"stderr={res.stderr} stdout={res.stdout}"


@pytest.mark.asyncio
async def test_1_4_hitl_approve_rejects_non_ip_target_for_ip_actions(clean_final_db, monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "test-final-key")
    headers = {"X-API-Key": "test-final-key"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for bad_target in ("999.999.999.999", "hello", "evil.example.com"):
            resp = await client.post(
                "/audit/approve",
                headers=headers,
                json={
                    "action_id": "ACT-BAD-TARGET",
                    "target": bad_target,
                    "action_type": "FIREWALL_BLOCK_IP",
                },
            )
            assert resp.status_code == 422, f"Expected 422 for {bad_target}, got {resp.status_code}"


@pytest.mark.asyncio
async def test_1_5_authenticated_operator_exempt_from_edge_throttle(monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "op-secret-key")
    monkeypatch.setenv("DEMO_MODE", "false")

    sub = FastAPI()
    lim = SlidingWindowRateLimiter(window_seconds=10, max_requests=2, temp_block_seconds=30)
    sub.add_middleware(
        RateLimitMiddleware,
        limiter=lim,
        exempt_paths=["/auth/logout"],
        exempt_predicate=is_authenticated_request,
    )

    @sub.get("/events")
    async def events_stub():
        return {"ok": True}

    @sub.post("/auth/logout")
    async def logout_stub():
        return {"logged_out": True}

    token = create_session_token("operator")
    async with AsyncClient(transport=ASGITransport(app=sub), base_url="http://test") as client:
        # Authenticated operator polling via X-API-Key or signed cookie never hits 429
        for _ in range(8):
            assert (await client.get("/events", headers={"X-API-Key": "op-secret-key"})).status_code == 200
            assert (await client.get("/events", cookies={"prohori_session": token})).status_code == 200

        # Unauthenticated burst still triggers 429 on request 3, yet /auth/logout remains reachable
        assert (await client.get("/events")).status_code == 200
        assert (await client.get("/events")).status_code == 200
        assert (await client.get("/events")).status_code == 429
        assert (await client.post("/auth/logout")).status_code == 200


@pytest.mark.asyncio
async def test_1_6_deception_spool_drains_without_new_event(tmp_path, monkeypatch):
    from sensors.deception import main as dec_main

    delivered: list[dict] = []

    class _OkResp:
        status_code = 201

    class _OkClient:
        def __init__(self, *args, **kwargs):
            assert kwargs.get("trust_env") is False

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            delivered.append(json)
            return _OkResp()

    spool_file = tmp_path / "dec_flush.json"
    orig_path = dec_main._QUEUE_FILE_PATH
    try:
        dec_main._QUEUE_FILE_PATH = spool_file
        dec_main._FAILED_EVENT_QUEUE.clear()
        dec_main._FAILED_EVENT_QUEUE.append(
            {"source": "honeypot", "severity": "high", "type": "spooled_probe", "details": {"source_ip": "198.51.100.5"}}
        )
        dec_main._persist_queue_to_spool()
        monkeypatch.setattr(dec_main.httpx, "AsyncClient", _OkClient)

        await dec_main.emit_security_event(None)
        assert len(delivered) == 1
        assert delivered[0]["type"] == "spooled_probe"
        assert len(dec_main._FAILED_EVENT_QUEUE) == 0
        assert not spool_file.exists()
    finally:
        dec_main._FAILED_EVENT_QUEUE.clear()
        dec_main._QUEUE_FILE_PATH = orig_path


@pytest.mark.asyncio
async def test_1_8_idempotency_key_conflict_returns_409(clean_final_db, monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "test-final-idem")
    headers = {"X-API-Key": "test-final-idem", "Idempotency-Key": "idem-conflict-001"}

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        p1 = {
            "source": "honeypot",
            "severity": "high",
            "type": "login_attempt_burst",
            "details": {"source_ip": "198.51.100.31", "attempts": 5},
        }
        r1 = await client.post("/events", headers=headers, json=p1)
        assert r1.status_code == 201

        # Exact retry is idempotent
        r2 = await client.post("/events", headers=headers, json=p1)
        assert r2.status_code == 201
        assert r2.json()["id"] == r1.json()["id"]

        # Same Idempotency-Key with a DIFFERENT payload returns HTTP 409 Conflict
        p2 = {
            "source": "honeypot",
            "severity": "critical",
            "type": "jndi_injection",
            "details": {"source_ip": "198.51.100.32", "payload": "${jndi:ldap://x}"},
        }
        r3 = await client.post("/events", headers=headers, json=p2)
        assert r3.status_code == 409


@pytest.mark.asyncio
async def test_1_8_postgres_fallback_uses_data_dir(tmp_path, monkeypatch, caplog):
    orig_engine = database.engine
    orig_sessionmaker = database.AsyncSessionLocal
    orig_url = database.settings.DATABASE_URL

    class _FailConn:
        async def __aenter__(self):
            raise ConnectionRefusedError("postgres connection refused")

        async def __aexit__(self, *args):
            return False

    class _FailEngine:
        def begin(self):
            return _FailConn()

    try:
        data_dir = tmp_path / "prohori_data"
        monkeypatch.setenv("PROHORI_DATA_DIR", str(data_dir))
        monkeypatch.setattr(database.settings, "DATABASE_URL", "postgresql+asyncpg://u:SECRET@127.0.0.1:59999/db")
        monkeypatch.setattr(database, "engine", _FailEngine())
        with caplog.at_level(logging.WARNING, logger="prohori.db"):
            await database.init_db()
        assert (data_dir / "prohori.db").exists()
        assert "SECRET" not in caplog.text
    finally:
        database.engine = orig_engine
        database.AsyncSessionLocal = orig_sessionmaker
        database.settings.DATABASE_URL = orig_url


@pytest.mark.asyncio
async def test_semantic_offline_citations_dos_and_heartbeat():
    provider = DeterministicOfflineProvider()
    dos_raw = await provider.generate(
        "- Event Type: dos_attack\n"
        "- Reported Sensor Severity: critical\n"
        '- Scrubbed Telemetry Details: {"source_ip": "198.51.100.50", "count": 900}\n'
        "Return a single JSON object."
    )
    dos_obj = json.loads(dos_raw)
    assert dos_obj["mitre_technique"] == "T1499.002"
    assert "T1110.001" not in dos_obj["citations"]
    assert "T1190" not in dos_obj["citations"]

    bf_raw = await provider.generate(
        "- Event Type: brute_force_ssh\n"
        "- Reported Sensor Severity: critical\n"
        '- Scrubbed Telemetry Details: {"source_ip": "198.51.100.51", "attempts": 40}\n'
        "Return a single JSON object."
    )
    bf_obj = json.loads(bf_raw)
    assert bf_obj["mitre_technique"] == "T1110.001"
    assert "T1190" not in bf_obj["citations"]

    hb_raw = await provider.generate(
        "- Event Type: heartbeat\n"
        "- Reported Sensor Severity: info\n"
        '- Scrubbed Telemetry Details: {"source_ip": "127.0.0.1"}\n'
        "Return a single JSON object."
    )
    hb_obj = json.loads(hb_raw)
    assert hb_obj["citations"] == []
    assert hb_obj["mitre_technique"] is None
    assert hb_obj["requires_human_approval"] is False



# ---------------------------------------------------------------------------
# P0/P1 Presentation-Readiness Regression Tests (2026-12-24)
# ---------------------------------------------------------------------------


def test_p0_offline_firewall_ask_rejects_injection_and_supports_ipv6():
    provider = DeterministicOfflineProvider()

    # Injection / malformed IP must never be interpolated into shell rules
    bad_ans, bad_cites = provider.generate_answer(
        question="How do I block this IP with firewall commands?",
        event_context={"details": {"source_ip": "999.999.1.1; rm -rf / #"}},
        recent_events=[{"details": {"source_ip": "198.51.100.77"}}],
        target_lang="en",
    )
    assert "rm -rf" not in bad_ans
    assert "999.999.1.1" not in bad_ans
    assert isinstance(bad_cites, list)

    # Missing source_ip must NOT borrow an unrelated IP from recent_events
    missing_ans, _ = provider.generate_answer(
        question="Give me iptables block command",
        event_context={"details": {}},
        recent_events=[{"details": {"source_ip": "198.51.100.77"}}],
        target_lang="en",
    )
    assert "198.51.100.77" not in missing_ans

    # Valid IPv6 must emit ip6tables / ipv6 access-list commands
    v6_ans, _ = provider.generate_answer(
        question="Give me firewall command to block attacker",
        event_context={"details": {"source_ip": "2001:db8::42"}},
        recent_events=[],
        target_lang="en",
    )
    assert "ip6tables" in v6_ans
    assert "2001:db8::42" in v6_ans


@pytest.mark.asyncio
async def test_p0_offline_triage_unmatched_and_out_of_scope_ask():
    provider = DeterministicOfflineProvider()

    # Unmatched event with unrelated RAG context must NOT fabricate T1110.001 or steal CVE-2023-38606
    raw = await provider.generate(
        prompt=(
            'Event:\n{\n  "source": "custom",\n  "type": "unclassified_telemetry",\n'
            '  "details": {"note": "generic event"}\n}\n\n'
            "Relevant Security Knowledge Context:\n[CVE-2023-38606] Unrelated RAG leakage"
        ),
        format="json",
    )
    verdict = json.loads(raw)
    assert verdict["mitre_technique"] is None
    assert "CVE-2023-38606" not in verdict["citations"]
    assert "T1110.001" not in verdict["citations"]

    # Out-of-scope ask must abstain instead of defaulting to Brute Force / recent_events
    oop_ans, oop_cites = provider.generate_answer(
        question="Give me a biryani recipe",
        event_context={},
        recent_events=[{"source": "deception", "type": "brute_force", "details": {"source_ip": "198.51.100.99"}}],
        target_lang="en",
    )
    assert "Brute Force" not in oop_ans
    assert oop_cites == []


@pytest.mark.asyncio
async def test_p0_triage_agent_unknown_event_has_no_mitre_technique():
    from analyst.agents.triage import triage_agent

    verdict = await triage_agent.triage_event(
        {"source": "custom", "type": "health_ping", "details": {"note": "unclassified telemetry ping"}}
    )
    assert verdict["mitre_technique"] is None


@pytest.mark.asyncio
async def test_p0_ask_prioritizes_explicit_kb_id_and_grounds_citations():
    from analyst.ask import analyst_assistant

    res = await analyst_assistant.answer_question(
        question="Explain MITRE T1110.001",
        recent_events=[{"source": "discovery", "type": "cve_detected", "details": {"cve": "CVE-2021-44228"}}],
        language_override="en",
    )
    assert "T1110.001" in res["citations"]


@pytest.mark.asyncio
async def test_p1_auth_login_exempt_during_unauthenticated_flood(monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "flood-secret-key")
    monkeypatch.setenv("DEMO_MODE", "false")

    # Verify production app actually exempts /auth/login from RateLimitMiddleware
    rl_mw = [
        mw for mw in app.user_middleware
        if getattr(mw, "cls", None) is RateLimitMiddleware
    ]
    assert rl_mw, "Expected RateLimitMiddleware on FastAPI app"
    exempt_paths = list(rl_mw[0].kwargs.get("exempt_paths") or [])
    assert "/auth/login" in exempt_paths

    # Exercise exact exempt_paths + real auth_router under a triggered 429 flood
    from api.app.routes.auth import router as auth_router

    sub = FastAPI()
    lim = SlidingWindowRateLimiter(window_seconds=10, max_requests=2, temp_block_seconds=30)
    sub.add_middleware(
        RateLimitMiddleware,
        limiter=lim,
        exempt_paths=exempt_paths,
        exempt_predicate=is_authenticated_request,
    )
    sub.include_router(auth_router)

    @sub.get("/events")
    async def events_stub():
        return {"events": []}

    async with AsyncClient(transport=ASGITransport(app=sub), base_url="http://test") as client:
        statuses = [(await client.get("/events")).status_code for _ in range(4)]
        assert 429 in statuses, f"Expected flood on /events to trigger 429, got {statuses}"

        # Operator login must remain reachable despite active IP flood block
        login_resp = await client.post("/auth/login", json={"api_key": "flood-secret-key"})
        assert login_resp.status_code == 200


@pytest.mark.asyncio
async def test_p1_audit_approve_rejects_special_ip_targets(clean_final_db, monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "special-ip-secret")
    headers = {"X-API-Key": "special-ip-secret"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for special_ip in ("0.0.0.0", "255.255.255.255", "224.0.0.1", "fe80::1", "::1", "127.0.0.1"):
            resp = await client.post(
                "/audit/approve",
                headers=headers,
                json={
                    "action_id": "ACT-SPECIAL-IP",
                    "target": special_ip,
                    "action_type": "FIREWALL_BLOCK_IP",
                },
            )
            assert resp.status_code == 400, f"Expected 400 for {special_ip}, got {resp.status_code}"


def test_p0_weak_or_placeholder_api_key_rejected(monkeypatch):
    from api.app.auth import get_configured_api_key

    for bad_key in ("CHANGE_ME_GENERATE_RANDOM_KEY", "<paste-key-here>", "short", "secret"):
        monkeypatch.setenv("PROHORI_API_KEY", bad_key)
        assert get_configured_api_key() is None, f"Weak/placeholder key should be rejected: {bad_key}"


@pytest.mark.asyncio
async def test_p1_ingest_normalizes_spoofed_occurrence_count(clean_final_db, monkeypatch):
    monkeypatch.setenv("PROHORI_API_KEY", "ingest-norm-secret")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/events",
            headers={"X-API-Key": "ingest-norm-secret"},
            json={
                "source": "honeypot",
                "severity": "medium",
                "type": "honeypot_probe",
                "details": {
                    "source_ip": "198.51.100.44",
                    "occurrence_count": 9999,
                    "deduplicated": True,
                },
            },
        )
        assert resp.status_code == 201
        details = resp.json()["details"]
        assert details["occurrence_count"] == 1
        assert "deduplicated" not in details


def test_p1_redaction_scrubs_pem_card_phone_privkey_cookie_otp():
    from analyst.redaction import redact_data

    scrubbed = redact_data(
        {
            "privkey": "secret-pem-body",
            "cookie": "sid=abc123",
            "otp": "948271",
            "notes": (
                "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAK\n-----END RSA PRIVATE KEY----- "
                "card 4111 2222 3333 4444 phone +8801712345678"
            ),
        }
    )
    assert scrubbed["privkey"] == "[REDACTED_CREDENTIAL]"
    assert scrubbed["cookie"] == "[REDACTED_CREDENTIAL]"
    assert scrubbed["otp"] == "[REDACTED_CREDENTIAL]"
    assert "MIIEowIBAAK" not in scrubbed["notes"]
    assert "4111 2222 3333 4444" not in scrubbed["notes"]
    assert "+8801712345678" not in scrubbed["notes"]


@pytest.mark.asyncio
async def test_p1_ratelimiter_trailing_slash_not_exempt():
    sub = FastAPI()
    lim = SlidingWindowRateLimiter(window_seconds=10, max_requests=1, temp_block_seconds=30)
    sub.add_middleware(RateLimitMiddleware, limiter=lim, exempt_paths=["/healthz"])

    @sub.get("/healthz")
    async def hz():
        return {"ok": True}

    @sub.get("/healthz/")
    async def hz_slash():
        return {"ok": True}

    async with AsyncClient(transport=ASGITransport(app=sub), base_url="http://test") as client:
        assert (await client.get("/healthz")).status_code == 200
        assert (await client.get("/healthz")).status_code == 200
        assert (await client.get("/healthz/")).status_code == 200
        assert (await client.get("/healthz/")).status_code == 429
