"""
Target Allowlist Enforcement Guard for Asset Discovery Sensor.
MANDATORY DEFENSIVE SAFETY BOUNDARY.
Strictly ensures that asset discovery ONLY runs against explicitly allowlisted lab machines.
Any off-list scan attempt is immediately rejected and recorded in the audit log.
"""

import ipaddress
import logging
import os
import re
import socket

logger = logging.getLogger("prohori.discovery.guard")

DEFAULT_ALLOWLIST = [
    "127.0.0.1",
    "localhost",
    "::1",
]

# Unconditionally blocked SSRF / cloud-metadata destinations
BLOCKED_METADATA_HOSTS = {
    "169.254.169.254",
    "metadata.google.internal",
    "metadata.goog",
    "metadata",
    "fd00:ec2::254",
}
BLOCKED_LINK_LOCAL_NETS = (
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("fe80::/10"),
)
SAFE_HOST_PATTERN = re.compile(r"^[A-Za-z0-9._:\[\]-]+$")


class TargetNotAllowlistedError(Exception):
    """Raised when an unauthorized scan target is supplied."""


def _unwrap_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        return ip_obj.ipv4_mapped
    return ip_obj


def _is_blocked_metadata_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    unwrapped = _unwrap_ip(ip_obj)
    if str(unwrapped).lower() in BLOCKED_METADATA_HOSTS:
        return True
    return any(unwrapped in net for net in BLOCKED_LINK_LOCAL_NETS)


class TargetAllowlistGuard:
    def __init__(self, allowed_targets: list[str] | None = None):
        env_allowlist = os.getenv("DISCOVERY_ALLOWLIST")
        if env_allowlist:
            self.allowlist_raw = [t.strip() for t in env_allowlist.split(",") if t.strip()]
        else:
            self.allowlist_raw = allowed_targets or list(DEFAULT_ALLOWLIST)

        self.allowed_networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
        self.allowed_hosts: set[str] = set()

        for item in self.allowlist_raw:
            try:
                if "/" in item:
                    self.allowed_networks.append(ipaddress.ip_network(item, strict=False))
                else:
                    self.allowed_hosts.add(item.lower())
                    try:
                        ip_obj = _unwrap_ip(ipaddress.ip_address(item))
                        self.allowed_networks.append(ipaddress.ip_network(ip_obj))
                    except ValueError:
                        pass
            except Exception as e:
                logger.warning(f"Error parsing allowlist entry '{item}': {e}")

    def resolve_and_verify(self, target: str) -> str:
        """Resolve and strictly verify target host/IP against allowlist (fails closed on DNS error).

        Returns the verified normalized IP address so callers connect directly to the validated IP
        and avoid DNS-rebinding TOCTOU races.
        """
        cleaned = target.strip().lower()
        if cleaned.startswith("[") and cleaned.endswith("]"):
            cleaned = cleaned[1:-1]

        if not cleaned or len(cleaned) > 255 or not SAFE_HOST_PATTERN.fullmatch(cleaned):
            raise TargetNotAllowlistedError(
                f"SECURITY BOUNDARY VIOLATION: Refused non-allowlisted target '{target}'."
            )

        if cleaned in BLOCKED_METADATA_HOSTS:
            raise TargetNotAllowlistedError(
                f"SECURITY BOUNDARY VIOLATION: Refused blocked metadata target '{target}'."
            )

        # Literal IP address / CIDR verification (including IPv4-mapped IPv6 unwrapping)
        try:
            target_ip = _unwrap_ip(ipaddress.ip_address(cleaned))
            if _is_blocked_metadata_ip(target_ip):
                raise TargetNotAllowlistedError(
                    f"SECURITY BOUNDARY VIOLATION: Refused metadata/link-local IP '{target}'."
                )
            if any(target_ip in net for net in self.allowed_networks):
                return str(target_ip)
            raise TargetNotAllowlistedError(
                f"SECURITY BOUNDARY VIOLATION: Refused off-list IP target '{target}'."
            )
        except ValueError:
            pass

        # Hostname match: exact allowlist membership + mandatory DNS resolution (fail closed)
        if cleaned not in self.allowed_hosts:
            raise TargetNotAllowlistedError(
                f"SECURITY BOUNDARY VIOLATION: Refused non-allowlisted host '{target}'."
            )

        try:
            addr_info = socket.getaddrinfo(cleaned, None, proto=socket.IPPROTO_TCP)
        except socket.gaierror as exc:
            raise TargetNotAllowlistedError(
                f"SECURITY BOUNDARY VIOLATION: DNS resolution failed for allowlisted host '{target}' (fail-closed)."
            ) from exc

        resolved_ips = [str(entry[4][0]).split("%")[0] for entry in addr_info if entry[4]]
        if not resolved_ips:
            raise TargetNotAllowlistedError(
                f"SECURITY BOUNDARY VIOLATION: No routable addresses resolved for '{target}'."
            )

        verified_ipv4: list[str] = []
        verified_any: list[str] = []
        for raw_ip in resolved_ips:
            resolved = _unwrap_ip(ipaddress.ip_address(raw_ip))
            if _is_blocked_metadata_ip(resolved):
                raise TargetNotAllowlistedError(
                    f"SECURITY BOUNDARY VIOLATION: Host '{target}' resolved to blocked address '{resolved}'."
                )
            is_permitted = (
                (cleaned == "localhost" and resolved.is_loopback)
                or any(resolved in net for net in self.allowed_networks)
            )
            if not is_permitted:
                raise TargetNotAllowlistedError(
                    f"SECURITY BOUNDARY VIOLATION: Host '{target}' resolved to off-list address '{resolved}'."
                )
            ip_str = str(resolved)
            verified_any.append(ip_str)
            if isinstance(resolved, ipaddress.IPv4Address):
                verified_ipv4.append(ip_str)

        return verified_ipv4[0] if verified_ipv4 else verified_any[0]

    def is_allowed(self, target: str) -> bool:
        """Evaluate if target host/IP is strictly within configured defensive allowlist."""
        try:
            self.resolve_and_verify(target)
            return True
        except TargetNotAllowlistedError:
            return False

    def verify_or_raise(self, target: str) -> str:
        """Enforces allowlist. Raises TargetNotAllowlistedError if off-list and returns verified IP."""
        try:
            return self.resolve_and_verify(target)
        except TargetNotAllowlistedError as exc:
            audit_msg = str(exc)
            logger.error(audit_msg)
            raise


allowlist_guard = TargetAllowlistGuard()

