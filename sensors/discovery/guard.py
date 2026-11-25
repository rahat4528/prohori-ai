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
    "10.0.0.0/8",      # Internal lab subnets
    "172.16.0.0/12",
    "192.168.0.0/16",
    "10.10.10.0/24"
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

    def is_allowed(self, target: str) -> bool:
        """Evaluate if target host/IP is strictly within configured defensive allowlist."""
        cleaned = target.strip().lower()
        if cleaned.startswith("[") and cleaned.endswith("]"):
            cleaned = cleaned[1:-1]

        if not cleaned or len(cleaned) > 255 or not SAFE_HOST_PATTERN.fullmatch(cleaned):
            return False

        if cleaned in BLOCKED_METADATA_HOSTS:
            return False

        # Check IP address / CIDR (including IPv4-mapped IPv6 unwrapping)
        try:
            target_ip = _unwrap_ip(ipaddress.ip_address(cleaned))
            if _is_blocked_metadata_ip(target_ip):
                return False
            return any(target_ip in net for net in self.allowed_networks)
        except ValueError:
            pass

        # Hostname match: verify exact host entry and prevent DNS rebinding to metadata/off-list IPs
        if cleaned in self.allowed_hosts:
            try:
                addr_info = socket.getaddrinfo(cleaned, None, proto=socket.IPPROTO_TCP)
                resolved_ips = {str(entry[4][0]).split("%")[0] for entry in addr_info if entry[4]}
                for raw_ip in resolved_ips:
                    resolved = _unwrap_ip(ipaddress.ip_address(raw_ip))
                    if _is_blocked_metadata_ip(resolved):
                        return False
                    if cleaned == "localhost" and resolved.is_loopback:
                        continue
                    if not any(resolved in net for net in self.allowed_networks):
                        return False
            except socket.gaierror:
                # Non-DNS internal container aliases ("api", "db", mock hostnames) pass exact allowlist
                pass
            return True

        return False

    def verify_or_raise(self, target: str) -> None:
        """Enforces allowlist. Raises TargetNotAllowlistedError if off-list."""
        if not self.is_allowed(target):
            audit_msg = f"SECURITY BOUNDARY VIOLATION: Refused scan against non-allowlisted target '{target}'."
            logger.error(audit_msg)
            raise TargetNotAllowlistedError(audit_msg)


allowlist_guard = TargetAllowlistGuard()

