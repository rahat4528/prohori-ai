"""
Sliding-Window Rate Limiter with Progressive Escalation.
DEFENSIVE LAB-SCOPED GUARD.
Protects endpoints against flood, brute-force, and resource exhaustion.
Includes TTL expiry, CIDR allowlisting (anti-lockout), NAT headroom, and bounded memory.
"""

import ipaddress
import os
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass
class LimiterDecision:
    allowed: bool
    status_code: int = 200
    retry_after: int = 0
    escalation: str = "normal"  # normal, warn, temp_block, extended_block, denylist, allowlist
    count: int = 0
    limit: int = 10
    window: str = "10s"
    message: str = "OK"


class SlidingWindowRateLimiter:
    def __init__(
        self,
        window_seconds: int = 10,
        max_requests: int = 10,
        warn_ratio: float = 0.7,
        temp_block_seconds: int = 30,
        extended_block_seconds: int = 180,
        repeat_offender_threshold: int = 2,
        max_tracked_ips: int = 10000,
        nat_multiplier: int = 3,
        offense_ttl_seconds: int = 3600,
    ):
        self.window_seconds = window_seconds
        self.max_requests = max_requests
        self.warn_threshold = int(max_requests * warn_ratio)
        self.temp_block_seconds = temp_block_seconds
        self.extended_block_seconds = extended_block_seconds
        self.repeat_offender_threshold = repeat_offender_threshold
        self.max_tracked_ips = max_tracked_ips
        self.nat_multiplier = max(1, nat_multiplier)
        self.offense_ttl_seconds = max(1, offense_ttl_seconds)

        # Sets & CIDR networks for explicit access control
        self.allowlist: set[str] = set()
        self.allowlist_networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
        self._denylist_expiries: dict[str, float | None] = {}
        self.shared_nat_ips: set[str] = set()

        # Load configured owner allowlist and shared NAT IPs if provided
        self._load_env_lists()

        # In-memory tracking
        # ip -> list of unix timestamps
        self.requests: dict[str, list[float]] = defaultdict(list)
        # ip -> unix timestamp until which IP is blocked
        self.blocks: dict[str, float] = {}
        # ip -> count of times blocked (for escalation) & timestamp of last offense
        self.offense_count: dict[str, int] = defaultdict(int)
        self.offense_last_seen: dict[str, float] = {}
        self._eval_ops = 0

    def _load_env_lists(self) -> None:
        raw_admin = os.getenv("ADMIN_ALLOWLIST_IPS", "")
        for item in raw_admin.split(","):
            entry = item.strip()
            if entry:
                self.add_to_allowlist(entry)
        raw_nat = os.getenv("SHARED_NAT_IPS", "")
        for item in raw_nat.split(","):
            entry = item.strip()
            if entry:
                self.shared_nat_ips.add(entry)

    @property
    def denylist(self) -> set[str]:
        """Return currently active (non-expired) denylisted IPs."""
        self._prune_expired_denylist(datetime.now(UTC).timestamp())
        return set(self._denylist_expiries.keys())

    def _prune_expired_denylist(self, now: float) -> None:
        expired = [ip for ip, exp in self._denylist_expiries.items() if exp is not None and now >= exp]
        for ip in expired:
            self._denylist_expiries.pop(ip, None)

    def _prune_tracked_state(self, now: float) -> None:
        self._prune_expired_denylist(now)
        expired_blocks = [ip for ip, until in self.blocks.items() if now >= until]
        for ip in expired_blocks:
            self.blocks.pop(ip, None)

        cutoff = now - self.window_seconds
        stale_ips = [ip for ip, ts_list in self.requests.items() if not ts_list or ts_list[-1] < cutoff]
        for ip in stale_ips:
            self.requests.pop(ip, None)

        # Prune offense history strictly by its own independent TTL (not request-window decay)
        stale_offenses = [
            ip
            for ip, last_ts in self.offense_last_seen.items()
            if ip not in self.blocks and (now - last_ts) >= self.offense_ttl_seconds
        ]
        for ip in stale_offenses:
            self.offense_last_seen.pop(ip, None)
            self.offense_count.pop(ip, None)

        # Enforce hard memory bound on tracked IPs without destroying active offense history unnecessarily
        while len(self.requests) > self.max_tracked_ips:
            oldest_ip = next(iter(self.requests))
            self.requests.pop(oldest_ip, None)
        while len(self.offense_count) > self.max_tracked_ips:
            oldest_offender = next(iter(self.offense_count))
            self.offense_count.pop(oldest_offender, None)
            self.offense_last_seen.pop(oldest_offender, None)

    def is_allowlisted(self, ip: str) -> bool:
        """Check literal allowlist set and configured CIDR networks."""
        cleaned = ip.strip()
        if cleaned in self.allowlist:
            return True
        if not self.allowlist_networks:
            return False
        try:
            ip_obj = ipaddress.ip_address(cleaned)
            return any(ip_obj in net for net in self.allowlist_networks)
        except ValueError:
            return False

    def add_to_allowlist(self, ip: str) -> None:
        entry = ip.strip()
        if not entry:
            return
        if "/" in entry:
            try:
                self.allowlist_networks.append(ipaddress.ip_network(entry, strict=False))
                return
            except ValueError:
                pass
        self.allowlist.add(entry)

    def remove_from_allowlist(self, ip: str) -> None:
        entry = ip.strip()
        self.allowlist.discard(entry)
        if "/" in entry:
            try:
                net = ipaddress.ip_network(entry, strict=False)
                self.allowlist_networks = [n for n in self.allowlist_networks if n != net]
            except ValueError:
                pass

    def add_to_denylist(self, ip: str, ttl_seconds: int | None = None, expires_at: float | None = None) -> bool:
        """Add IP to denylist unless protected/allowlisted. Returns False if refused."""
        cleaned = ip.strip()
        if not cleaned or self.is_allowlisted(cleaned):
            return False
        if expires_at is not None:
            expiry = expires_at
        elif ttl_seconds is not None and ttl_seconds > 0:
            expiry = datetime.now(UTC).timestamp() + ttl_seconds
        else:
            expiry = None
        self._denylist_expiries[cleaned] = expiry
        return True

    def remove_from_denylist(self, ip: str) -> None:
        self._denylist_expiries.pop(ip.strip(), None)

    def get_denylist_entries(self) -> list[dict[str, Any]]:
        """Return active denylist entries with ISO expiration timestamps."""
        now = datetime.now(UTC).timestamp()
        self._prune_expired_denylist(now)
        entries = []
        for ip, exp in sorted(self._denylist_expiries.items()):
            entries.append({
                "ip": ip,
                "expires_at": datetime.fromtimestamp(exp, tz=UTC).isoformat() if exp is not None else None,
            })
        return entries

    def evaluate(self, ip: str, path: str) -> LimiterDecision:
        now = datetime.now(UTC).timestamp()
        window_label = f"{self.window_seconds}s"
        self._eval_ops += 1
        if self._eval_ops % 200 == 0 or len(self.requests) > self.max_tracked_ips:
            self._prune_tracked_state(now)

        effective_limit = (
            self.max_requests * self.nat_multiplier if ip in self.shared_nat_ips else self.max_requests
        )
        effective_warn = int(effective_limit * (self.warn_threshold / max(1, self.max_requests)))

        # Check allowlist (supports exact IP and CIDR networks)
        if self.is_allowlisted(ip):
            return LimiterDecision(
                allowed=True,
                status_code=200,
                escalation="allowlist",
                count=0,
                limit=effective_limit,
                window=window_label,
                message="Allowlisted client"
            )

        # Check active denylist (auto-expires entries cleanly)
        self._prune_expired_denylist(now)
        if ip in self._denylist_expiries:
            exp = self._denylist_expiries[ip]
            retry = int(max(1, (exp - now))) if exp is not None else self.extended_block_seconds
            return LimiterDecision(
                allowed=False,
                status_code=403,
                retry_after=retry,
                escalation="denylist",
                count=effective_limit,
                limit=effective_limit,
                window=window_label,
                message="Access denied: IP in security denylist"
            )

        # Check active blocks
        blocked_until = self.blocks.get(ip, 0.0)
        if now < blocked_until:
            remaining = int(blocked_until - now) + 1
            offenses = self.offense_count[ip]
            escalation_stage = "extended_block" if offenses >= self.repeat_offender_threshold else "temp_block"
            return LimiterDecision(
                allowed=False,
                status_code=429,
                retry_after=remaining,
                escalation=escalation_stage,
                count=len(self.requests[ip]),
                limit=effective_limit,
                window=window_label,
                message=f"Rate limit exceeded. Escalated to {escalation_stage}."
            )

        # Prune older timestamps for sliding window
        cutoff = now - self.window_seconds
        timestamps = [ts for ts in self.requests[ip] if ts >= cutoff]
        timestamps.append(now)
        self.requests[ip] = timestamps
        count = len(timestamps)

        # Check if limit exceeded
        if count > effective_limit:
            self.offense_count[ip] += 1
            self.offense_last_seen[ip] = now
            offenses = self.offense_count[ip]

            if offenses >= self.repeat_offender_threshold:
                block_duration = self.extended_block_seconds
                escalation_stage = "extended_block"
            else:
                block_duration = self.temp_block_seconds
                escalation_stage = "temp_block"

            self.blocks[ip] = now + block_duration

            return LimiterDecision(
                allowed=False,
                status_code=429,
                retry_after=block_duration,
                escalation=escalation_stage,
                count=count,
                limit=effective_limit,
                window=window_label,
                message=f"Rate limit exceeded: {count}/{effective_limit} requests. Blocking for {block_duration}s."
            )

        # Warning zone
        if count >= max(1, effective_warn):
            return LimiterDecision(
                allowed=True,
                status_code=200,
                escalation="warn",
                count=count,
                limit=effective_limit,
                window=window_label,
                message=f"Warning: {count}/{effective_limit} requests in {window_label} window."
            )

        # Normal traffic
        return LimiterDecision(
            allowed=True,
            status_code=200,
            escalation="normal",
            count=count,
            limit=effective_limit,
            window=window_label,
            message="OK"
        )

    def reset(self) -> None:
        """Clear all state (for tests)."""
        self.requests.clear()
        self.blocks.clear()
        self.offense_count.clear()
        self.offense_last_seen.clear()
        self.allowlist.clear()
        self.allowlist_networks.clear()
        self._denylist_expiries.clear()
        self.shared_nat_ips.clear()
        self._eval_ops = 0


def build_configured_limiter(*, default_max_requests: int = 60) -> SlidingWindowRateLimiter:
    """Construct a unified SlidingWindowRateLimiter configured via shared environment variables."""
    return SlidingWindowRateLimiter(
        window_seconds=int(os.getenv("RATE_LIMIT_WINDOW_SEC", "10")),
        max_requests=int(os.getenv("RATE_LIMIT_MAX_REQUESTS", str(default_max_requests))),
        temp_block_seconds=int(os.getenv("TEMP_BLOCK_SEC", "30")),
        extended_block_seconds=int(os.getenv("EXTENDED_BLOCK_SEC", "180")),
        offense_ttl_seconds=int(os.getenv("RATE_LIMIT_OFFENSE_TTL_SEC", "3600")),
    )


# Default singleton instance used across API middleware and countermeasure enforcement
default_limiter = build_configured_limiter(default_max_requests=60)


