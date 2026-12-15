"""
Unit tests for API Abuse Guard (Rate Limiter Sensor)
"""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from sensors.ratelimiter.limiter import SlidingWindowRateLimiter
from sensors.ratelimiter.middleware import RateLimitMiddleware


def test_sliding_window_normal_and_warn():
    limiter = SlidingWindowRateLimiter(window_seconds=10, max_requests=5, warn_ratio=0.6)
    ip = "192.168.1.200"

    # Requests 1 to 2 -> normal
    d1 = limiter.evaluate(ip, "/api")
    assert d1.allowed is True
    assert d1.escalation == "normal"

    # Request 3 (>= 60% of 5) -> warn
    limiter.evaluate(ip, "/api")
    d3 = limiter.evaluate(ip, "/api")
    assert d3.allowed is True
    assert d3.escalation == "warn"


def test_sliding_window_temp_block_and_escalation():
    limiter = SlidingWindowRateLimiter(
        window_seconds=10,
        max_requests=3,
        temp_block_seconds=15,
        extended_block_seconds=60,
        repeat_offender_threshold=2
    )
    ip = "10.0.0.5"

    # 3 allowed
    for _ in range(3):
        assert limiter.evaluate(ip, "/test").allowed is True

    # 4th request exceeds limit -> first offense, temp_block
    d4 = limiter.evaluate(ip, "/test")
    assert d4.allowed is False
    assert d4.status_code == 429
    assert d4.escalation == "temp_block"
    assert d4.retry_after == 15

    # Simulate block expiration and another burst to test repeat offense
    limiter.blocks[ip] = 0.0  # expire block
    for _ in range(4):
        limiter.requests[ip].append(limiter.requests[ip][-1] + 1)

    # Next evaluation triggers second offense -> extended_block
    d_repeat = limiter.evaluate(ip, "/test")
    assert d_repeat.allowed is False
    assert d_repeat.escalation == "extended_block"
    assert d_repeat.retry_after == 60


def test_allowlist_and_denylist():
    limiter = SlidingWindowRateLimiter(window_seconds=10, max_requests=2)
    limiter.add_to_allowlist("127.0.0.1")
    limiter.add_to_denylist("6.6.6.6")

    # Allowlisted never blocked
    for _ in range(10):
        d = limiter.evaluate("127.0.0.1", "/api")
        assert d.allowed is True
        assert d.escalation == "allowlist"

    # Denylisted immediately denied 403
    d_deny = limiter.evaluate("6.6.6.6", "/api")
    assert d_deny.allowed is False
    assert d_deny.status_code == 403
    assert d_deny.escalation == "denylist"


@pytest.mark.asyncio
async def test_middleware_integration(monkeypatch):
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "127.0.0.1")
    monkeypatch.setenv("ALLOW_CLIENT_IP_HEADER", "true")
    test_app = FastAPI()
    limiter = SlidingWindowRateLimiter(window_seconds=10, max_requests=2, temp_block_seconds=5)

    emitted_events = []

    def mock_callback(event):
        emitted_events.append(event)

    test_app.add_middleware(
        RateLimitMiddleware,
        limiter=limiter,
        event_callback=mock_callback,
        exempt_paths=["/healthz"]
    )

    @test_app.get("/data")
    async def get_data():
        return {"hello": "world"}

    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Request 1 & 2 -> OK
        r1 = await client.get("/data", headers={"x-client-ip": "8.8.8.8"})
        assert r1.status_code == 200
        r2 = await client.get("/data", headers={"x-client-ip": "8.8.8.8"})
        assert r2.status_code == 200

        # Request 3 -> 429 Too Many Requests
        r3 = await client.get("/data", headers={"x-client-ip": "8.8.8.8"})
        assert r3.status_code == 429
        assert "Retry-After" in r3.headers
        assert r3.json()["error"] == "rate_limit_exceeded"

        # Check emitted event
        assert len(emitted_events) == 1
        ev = emitted_events[0]
        assert ev["source"] == "ratelimiter"
        assert ev["type"] == "blocked_request"
        assert ev["details"]["source_ip"] == "8.8.8.8"


@pytest.mark.asyncio
async def test_ratelimiter_ignores_spoofed_headers_and_ttl_and_nat(monkeypatch):
    import time

    from sensors.ratelimiter.main import app as guard_app

    # 1. Standalone /healthz returns 200 even without running upstream
    transport = ASGITransport(app=guard_app)
    async with AsyncClient(transport=transport, base_url="http://test") as guard_client:
        hz = await guard_client.get("/healthz")
        assert hz.status_code == 200
        assert hz.json()["sensor"] == "ratelimiter"

    # 2. Denylist TTL expiry + CIDR allowlist safeguard + NAT multiplier
    limiter = SlidingWindowRateLimiter(window_seconds=10, max_requests=2, nat_multiplier=3)
    limiter.add_to_allowlist("10.10.0.0/24")
    assert limiter.add_to_denylist("10.10.0.55") is False
    assert limiter.add_to_denylist("198.51.100.6", ttl_seconds=1) is True
    assert "198.51.100.6" in limiter.denylist
    time.sleep(1.1)
    assert "198.51.100.6" not in limiter.denylist

    limiter.shared_nat_ips.add("192.0.2.10")
    for _ in range(5):
        assert limiter.evaluate("192.0.2.10", "/api").allowed is True

    # 3. Spoofed X-Forwarded-For / X-Client-IP ignored by default and right-to-left behind proxy
    monkeypatch.delenv("TRUSTED_PROXY_IPS", raising=False)
    monkeypatch.delenv("ALLOW_CLIENT_IP_HEADER", raising=False)
    untrusted_app = FastAPI()
    rl = SlidingWindowRateLimiter(window_seconds=10, max_requests=10)
    mw = RateLimitMiddleware(untrusted_app, limiter=rl)

    from starlette.requests import Request as StarletteRequest

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/data",
        "headers": [
            (b"x-forwarded-for", b"9.9.9.9, 203.0.113.44"),
            (b"x-client-ip", b"1.1.1.1"),
        ],
        "client": ("127.0.0.1", 50000),
    }
    req = StarletteRequest(scope)
    assert mw.get_client_ip(req) == "127.0.0.1"

    # Behind trusted proxy: prepended fake hop 9.9.9.9 is ignored, rightmost untrusted 203.0.113.44 wins
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "127.0.0.1")
    assert mw.get_client_ip(req) == "203.0.113.44"


@pytest.mark.asyncio
async def test_p1_10_exact_exempt_path_offense_ttl_and_proxy_body_limit(monkeypatch):
    """P1-10: Exact-path exemptions, persistent offense escalation across windows, and bounded proxy body."""
    # 1. Offense history must outlive request-window pruning
    lim = SlidingWindowRateLimiter(
        window_seconds=1,
        max_requests=1,
        temp_block_seconds=1,
        extended_block_seconds=30,
        repeat_offender_threshold=2,
        offense_ttl_seconds=600,
    )
    ip = "198.51.100.99"
    assert lim.evaluate(ip, "/a").allowed is True
    first_block = lim.evaluate(ip, "/a")
    assert first_block.allowed is False
    assert first_block.escalation == "temp_block"

    # Fast-forward > window_seconds and > temp_block_seconds, but < offense_ttl_seconds
    future = first_block.retry_after + 5.0
    lim.blocks[ip] = 0.0  # block expired
    lim.requests[ip] = [0.0]  # window timestamp stale
    lim.offense_last_seen[ip] = 100.0
    lim._prune_tracked_state(now=100.0 + future)
    assert ip not in lim.requests  # request window pruned
    assert lim.offense_count[ip] == 1  # offense history retained

    # Trigger 2nd burst -> escalates to extended_block
    lim.evaluate(ip, "/a")
    second_block = lim.evaluate(ip, "/a")
    assert second_block.allowed is False
    assert second_block.escalation == "extended_block"

    # 2. Exact exempt-path check ('/healthz-bypass' must NOT bypass '/healthz')
    mw_app = FastAPI()
    mw_lim = SlidingWindowRateLimiter(window_seconds=10, max_requests=1, temp_block_seconds=5)
    mw_app.add_middleware(RateLimitMiddleware, limiter=mw_lim, exempt_paths=["/healthz"])

    @mw_app.get("/healthz")
    async def hz():
        return {"ok": True}

    @mw_app.get("/healthz-bypass")
    async def hz_bypass():
        return {"bypass": True}

    async with AsyncClient(transport=ASGITransport(app=mw_app), base_url="http://test") as client:
        for _ in range(3):
            assert (await client.get("/healthz")).status_code == 200
        assert (await client.get("/healthz-bypass")).status_code == 200
        assert (await client.get("/healthz-bypass")).status_code == 429

    # 3. Standalone proxy rejects oversized request bodies (413) and WS upgrades (426)
    from sensors.ratelimiter import main as rl_main

    monkeypatch.setattr(rl_main, "MAX_PROXY_BODY_BYTES", 64)
    async with AsyncClient(transport=ASGITransport(app=rl_main.app), base_url="http://test") as proxy_client:
        oversized = await proxy_client.post("/events", content=b"x" * 128)
        assert oversized.status_code == 413
        ws_resp = await proxy_client.get("/stream", headers={"Upgrade": "websocket"})
        assert ws_resp.status_code == 426
        health = await proxy_client.get("/healthz")
        assert health.status_code == 200
        health_body = health.json()
        assert "last_emit_status" in health_body
        assert "last_emit_at" in health_body
        assert "last_emit_error" in health_body


def test_ratelimiter_websocket_proxy_relay_and_throttling(monkeypatch):
    """Part 2 §2.5: /stream proxies real WebSocket traffic when allowed and blocks abusive IPs."""
    import asyncio

    from starlette.testclient import TestClient
    from starlette.websockets import WebSocketDisconnect

    from sensors.ratelimiter import main as rl_main

    sent_to_upstream: list[str] = []
    captured_headers: dict[str, str] = {}

    class _FakeUpstreamWS:
        subprotocol = None

        def __init__(self):
            self._yielded = False

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def send(self, msg: str) -> None:
            sent_to_upstream.append(msg)

        def __aiter__(self):
            return self

        async def __anext__(self) -> str:
            if not self._yielded:
                self._yielded = True
                return '{"type":"upstream_ping"}'
            await asyncio.sleep(5)
            raise StopAsyncIteration

    def _fake_connect(*args, **kwargs):
        captured_headers.update(kwargs.get("additional_headers") or {})
        return _FakeUpstreamWS()

    rl_main.limiter.reset()
    monkeypatch.setattr(rl_main.websockets, "connect", _fake_connect)
    monkeypatch.setattr(rl_main.limiter, "max_requests", 1)

    try:
        with TestClient(rl_main.app) as client:
            with client.websocket_connect("/stream") as ws:
                msg = ws.receive_text()
                assert "upstream_ping" in msg
                ws.send_text("hello-upstream")

            assert "hello-upstream" in sent_to_upstream
            assert "x-forwarded-for" in captured_headers

            # Second immediate WebSocket connection exceeds max_requests=1 -> blocked before accept
            with pytest.raises(WebSocketDisconnect):
                with client.websocket_connect("/stream"):
                    pass
    finally:
        rl_main.limiter.reset()


@pytest.mark.asyncio
async def test_ratelimiter_persistent_disk_spool_and_flush(tmp_path, monkeypatch):
    """Step 5a: ratelimiter persists failed emits to disk and flushes when API recovers."""
    from sensors.ratelimiter import middleware as mw

    spool_file = tmp_path / "rl_spool.json"
    emit_status: dict = {"last_emit_status": "never", "last_emit_at": None, "last_emit_error": None}
    delivered: list[dict] = []

    class _DownClient:
        def __init__(self, *args, **kwargs):
            assert kwargs.get("trust_env") is False

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            raise RuntimeError("API unreachable")

    class _UpResp:
        status_code = 201

    class _UpClient:
        def __init__(self, *args, **kwargs):
            assert kwargs.get("trust_env") is False

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            delivered.append(json)
            return _UpResp()

    sample = {"source": "ratelimiter", "severity": "medium", "type": "blocked_request", "details": {"source_ip": "198.51.100.7"}}
    monkeypatch.setattr(mw.httpx, "AsyncClient", _DownClient)
    sent = await mw.flush_ratelimiter_spool("http://127.0.0.1:8000", emit_status, spool_file, extra_payload=sample)
    assert sent == 0
    assert spool_file.exists()
    assert len(mw.load_ratelimiter_spool(spool_file)) == 1
    assert emit_status["last_emit_status"] == "error"

    monkeypatch.setattr(mw.httpx, "AsyncClient", _UpClient)
    sent_after = await mw.flush_ratelimiter_spool("http://127.0.0.1:8000", emit_status, spool_file)
    assert sent_after == 1
    assert len(delivered) == 1
    assert not spool_file.exists()
    assert emit_status["last_emit_status"] == "ok"



