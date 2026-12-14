"""
Unit and Safety Tests for Defensive Asset Discovery Sensor
Specifically verifies that off-list targets are strictly blocked by the guard.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from sensors.discovery.cve_matcher import CVEMatcher
from sensors.discovery.guard import TargetAllowlistGuard, TargetNotAllowlistedError
from sensors.discovery.main import app


def test_allowlist_guard_allows_permitted_targets():
    guard = TargetAllowlistGuard(allowed_targets=["127.0.0.1", "localhost", "10.0.0.0/24"])

    assert guard.is_allowed("127.0.0.1") is True
    assert guard.is_allowed("localhost") is True
    assert guard.is_allowed("10.0.0.42") is True
    # Should not raise
    guard.verify_or_raise("10.0.0.42")


def test_allowlist_guard_strictly_refuses_off_list_targets():
    guard = TargetAllowlistGuard(allowed_targets=["127.0.0.1", "10.0.0.0/24"])

    forbidden_targets = [
        "8.8.8.8",
        "google.com",
        "1.1.1.1",
        "192.168.5.5",
        "203.0.113.195",
        "aws.amazon.com"
    ]

    for target in forbidden_targets:
        assert guard.is_allowed(target) is False
        with pytest.raises(TargetNotAllowlistedError) as exc_info:
            guard.verify_or_raise(target)
        assert "SECURITY BOUNDARY VIOLATION" in str(exc_info.value)


def test_cve_matcher():
    matcher = CVEMatcher()

    # Log4Shell match
    log4j_matches = matcher.match_banner("Apache Log4j/2.14.1 Enterprise Server")
    assert len(log4j_matches) > 0
    assert log4j_matches[0]["cve_id"] == "CVE-2021-44228"
    assert log4j_matches[0]["severity"] == "critical"

    # OpenSSH Terrapin match
    ssh_matches = matcher.match_banner("SSH-2.0-OpenSSH_8.9p1 Ubuntu")
    assert len(ssh_matches) > 0
    assert ssh_matches[0]["cve_id"] == "CVE-2023-38606"


@pytest.mark.asyncio
async def test_scan_endpoint_refuses_off_list():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/scan", json={"target": "8.8.8.8"})
        assert resp.status_code == 403
        data = resp.json()
        assert "SECURITY BOUNDARY VIOLATION" in data["detail"]


@pytest.mark.asyncio
async def test_scan_endpoint_allows_local():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Scan a non-listening high port on localhost
        resp = await client.post("/scan", json={"target": "127.0.0.1", "ports": [59999]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["allowlist_verified"] is True
        assert data["target"] == "127.0.0.1"


@pytest.mark.asyncio
async def test_allowlist_view_and_fail_closed_auth(monkeypatch):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Without key and DEMO_MODE=false -> fail closed (401)
        monkeypatch.setenv("DEMO_MODE", "false")
        monkeypatch.delenv("PROHORI_API_KEY", raising=False)
        assert (await client.get("/allowlist")).status_code == 401
        assert (await client.post("/scan", json={"target": "127.0.0.1"})).status_code == 401

        # With configured key -> require X-API-Key header
        monkeypatch.setenv("PROHORI_API_KEY", "disc-secret")
        assert (await client.get("/allowlist")).status_code == 401
        resp = await client.get("/allowlist", headers={"X-API-Key": "disc-secret"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "enforced"
        assert "DEFENSIVE_LAB_ONLY" in data["policy"]


def test_default_allowlist_restricts_lan_unless_configured(monkeypatch):
    """P0-5: Default allowlist must be loopback-only unless DISCOVERY_ALLOWLIST widens it."""
    monkeypatch.delenv("DISCOVERY_ALLOWLIST", raising=False)
    default_guard = TargetAllowlistGuard()
    assert default_guard.is_allowed("127.0.0.1") is True
    assert default_guard.is_allowed("localhost") is True
    assert default_guard.is_allowed("192.168.1.50") is False
    assert default_guard.is_allowed("10.0.0.1") is False


def test_guard_fails_closed_on_dns_error(monkeypatch):
    """P1-8: Unresolvable allowlisted hostnames fail closed instead of bypassing checks."""
    import socket

    def _fail_dns(*args, **kwargs):
        raise socket.gaierror("DNS lookup failed")

    monkeypatch.setattr(socket, "getaddrinfo", _fail_dns)
    guard = TargetAllowlistGuard(allowed_targets=["api", "127.0.0.1"])
    assert guard.is_allowed("api") is False
    with pytest.raises(TargetNotAllowlistedError):
        guard.verify_or_raise("api")


def test_cve_matcher_strict_version_and_no_fabricated_findings():
    """P1-9: Require strict versioned banners and label heuristics possible_unverified."""
    matcher = CVEMatcher()
    assert matcher.match_banner("", service="ssh", port=22) == []
    assert matcher.match_banner("no banner observed", service="ssh", port=22) == []
    # Random digit in IP/string without OpenSSH prefix must NOT false-positive on Terrapin
    assert matcher.match_banner("Server ready 8.0", service="ssh", port=22) == []
    matches = matcher.match_banner("SSH-2.0-OpenSSH_8.9p1 Ubuntu", service="ssh", port=22)
    assert len(matches) == 1
    assert matches[0]["cve_id"] == "CVE-2023-38606"
    assert matches[0]["confidence"] == "possible_unverified"
    assert matches[0]["verification_status"] == "banner_heuristic_only"


@pytest.mark.asyncio
async def test_scan_single_port_honest_banner_and_tls_443_skip(monkeypatch):
    """P1-9: Never fabricate '<service>_active' banners and avoid plaintext HEAD probes on port 443."""
    import asyncio

    from sensors.discovery import scanner

    written_payloads: list[bytes] = []

    class _FakeReader:
        async def read(self, _n: int) -> bytes:
            return b""

    class _FakeWriter:
        def write(self, data: bytes) -> None:
            written_payloads.append(data)

        async def drain(self) -> None:
            return None

        def close(self) -> None:
            return None

        async def wait_closed(self) -> None:
            return None

    async def _fake_open_conn(host: str, port: int):
        assert host == "127.0.0.1"
        return _FakeReader(), _FakeWriter()

    monkeypatch.setattr(asyncio, "open_connection", _fake_open_conn)
    res_80 = await scanner.scan_single_port("127.0.0.1", 80, connect_host="127.0.0.1")
    assert res_80 is not None
    assert res_80["banner"] == "no banner observed"
    assert res_80["banner_observed"] is False
    assert res_80["confidence"] == "inferred_from_port"
    assert any(b"HEAD /" in p for p in written_payloads)

    written_payloads.clear()
    res_443 = await scanner.scan_single_port("127.0.0.1", 443, connect_host="127.0.0.1")
    assert res_443 is not None
    assert written_payloads == []
    assert res_443["banner"] == "no banner observed"


