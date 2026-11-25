"""
Prohori AI - Trusted Proxy & Client IP Extraction Utilities.
Prevents X-Forwarded-For / X-Client-IP spoofing unless peer IP is explicitly trusted.
"""

import ipaddress
import os
from functools import lru_cache
from typing import Any


@lru_cache(maxsize=16)
def _parse_trusted_proxies(raw: str) -> tuple[tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...], frozenset[str]]:
    networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    literals: set[str] = set()
    for token in raw.split(","):
        item = token.strip().lower()
        if not item:
            continue
        try:
            if "/" in item:
                networks.append(ipaddress.ip_network(item, strict=False))
            else:
                ip_obj = ipaddress.ip_address(item)
                networks.append(ipaddress.ip_network(ip_obj))
                literals.add(str(ip_obj))
        except ValueError:
            # Support non-IP test harness peer labels (e.g., "testclient") ONLY if explicitly configured
            literals.add(item)
    return tuple(networks), frozenset(literals)


def _ip_matches_trusted(ip_str: str, networks: tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...], literals: frozenset[str]) -> bool:
    normalized = ip_str.strip().lower()
    if normalized in literals:
        return True
    try:
        ip_obj = ipaddress.ip_address(normalized)
        if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
            ip_obj = ip_obj.ipv4_mapped
        return any(ip_obj in net for net in networks)
    except ValueError:
        return False


def is_trusted_proxy(peer_host: str | None) -> bool:
    """Return True only if peer_host is explicitly listed in TRUSTED_PROXY_IPS."""
    if not peer_host:
        return False
    raw = os.getenv("TRUSTED_PROXY_IPS", "")
    if not raw.strip():
        return False
    networks, literals = _parse_trusted_proxies(raw)
    return _ip_matches_trusted(peer_host, networks, literals)


def extract_client_ip(request_or_ws: Any, default_host: str = "127.0.0.1") -> str:
    """Safely determine client IP without trusting spoofable headers from untrusted peers.

    When direct peer IS a configured trusted proxy (`TRUSTED_PROXY_IPS`):
    - Walks `X-Forwarded-For` right-to-left, skipping trusted proxy hops, returning
      the rightmost untrusted valid IP address (blocks client-side prepended spoofing).
    - Honors `X-Client-IP` ONLY if `ALLOW_CLIENT_IP_HEADER=true` and IP parses cleanly.
    """
    client = getattr(request_or_ws, "client", None)
    peer_ip = getattr(client, "host", None) or default_host

    if not is_trusted_proxy(peer_ip):
        return peer_ip

    headers = getattr(request_or_ws, "headers", {}) or {}
    raw_trusted = os.getenv("TRUSTED_PROXY_IPS", "")
    networks, literals = _parse_trusted_proxies(raw_trusted)

    forwarded = headers.get("x-forwarded-for")
    if forwarded:
        hops = [h.strip() for h in forwarded.split(",") if h.strip()]
        valid_hops: list[str] = []
        for hop in hops:
            try:
                parsed = ipaddress.ip_address(hop)
                valid_hops.append(str(parsed))
            except ValueError:
                continue

        # Walk right-to-left to find the first hop that is NOT one of our trusted proxies
        for hop in reversed(valid_hops):
            if not _ip_matches_trusted(hop, networks, literals):
                return hop
        if valid_hops:
            return valid_hops[0]

    if os.getenv("ALLOW_CLIENT_IP_HEADER", "false").lower() == "true":
        client_header = headers.get("x-client-ip")
        if client_header:
            candidate = client_header.strip()
            try:
                return str(ipaddress.ip_address(candidate))
            except ValueError:
                pass

    return peer_ip


def is_trusted_https_request(request: Any) -> bool:
    """Return True if the request arrived over TLS directly or via a trusted HTTPS proxy."""
    if getattr(getattr(request, "url", None), "scheme", "") == "https":
        return True
    peer_ip = getattr(getattr(request, "client", None), "host", None)
    if is_trusted_proxy(peer_ip):
        headers = getattr(request, "headers", {}) or {}
        return str(headers.get("x-forwarded-proto", "")).lower() == "https"
    return False
