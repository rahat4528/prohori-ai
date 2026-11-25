"""
Prohori AI - Non-Invasive Defensive Port & Service Scanner
Scans strictly allowlisted lab targets with graceful timeouts and banner grabbing.
"""

import asyncio
import logging
import re
from typing import Any

from .cve_matcher import cve_matcher
from .guard import TargetNotAllowlistedError, allowlist_guard

logger = logging.getLogger("prohori.discovery.scanner")
SAFE_HEADER_HOST_RE = re.compile(r"^[A-Za-z0-9._:\[\]-]+$")

DEFAULT_PORTS = [21, 22, 80, 443, 3000, 5432, 8000, 8080, 8081, 8082]

COMMON_SERVICES = {
    21: "ftp",
    22: "ssh",
    80: "http",
    443: "https",
    3000: "react_web_console",
    5432: "postgresql",
    8000: "prohori_event_api",
    8080: "http_proxy",
    8081: "deception_honeypot",
    8082: "ratelimiter_guard"
}


async def scan_single_port(host: str, port: int, timeout: float = 0.5) -> dict[str, Any] | None:
    """Attempt non-invasive TCP connection to determine port state and grab banner."""
    if not SAFE_HEADER_HOST_RE.fullmatch(host.strip()):
        return None
    safe_host = host.strip()
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(safe_host, port),
            timeout=timeout
        )

        banner = ""
        service_hint = COMMON_SERVICES.get(port, "unknown")

        try:
            # If HTTP port, send non-invasive HEAD request with CRLF-safe Host header
            if service_hint in ("http", "https", "prohori_event_api", "deception_honeypot", "http_proxy", "react_web_console"):
                writer.write(b"HEAD / HTTP/1.0\r\nHost: " + safe_host.encode("ascii") + b"\r\n\r\n")
                await writer.drain()

            # Read initial response / banner
            raw_banner = await asyncio.wait_for(reader.read(256), timeout=0.6)
            banner = raw_banner.decode(errors="ignore").strip().splitlines()[0] if raw_banner else ""
        except Exception:
            pass
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass

        # Check CVE matches
        cve_matches = cve_matcher.match_banner(banner, service=service_hint, port=port)

        return {
            "port": port,
            "state": "open",
            "protocol": "tcp",
            "service": service_hint,
            "banner": banner or f"{service_hint}_active",
            "cve_matches": cve_matches
        }

    except (TimeoutError, ConnectionRefusedError, OSError):
        return None


async def scan_target(host: str, ports: list[int] | None = None) -> dict[str, Any]:
    """Scan an allowlisted target host for active ports, service banners, and CVEs."""
    cleaned_host = host.strip()
    if not SAFE_HEADER_HOST_RE.fullmatch(cleaned_host):
        raise TargetNotAllowlistedError(
            f"SECURITY BOUNDARY VIOLATION: Rejected malformed target '{host}'."
        )
    # Step 1: Enforce allowlist boundary strictly
    allowlist_guard.verify_or_raise(cleaned_host)

    target_ports = ports or DEFAULT_PORTS
    logger.info(f"Initiating defensive scan on allowlisted target '{cleaned_host}' ({len(target_ports)} ports)...")

    tasks = [scan_single_port(cleaned_host, p) for p in target_ports]
    results = await asyncio.gather(*tasks)

    open_services = [r for r in results if r is not None]

    return {
        "target": cleaned_host,
        "allowlist_verified": True,
        "ports_scanned": len(target_ports),
        "open_ports_count": len(open_services),
        "services": open_services
    }

