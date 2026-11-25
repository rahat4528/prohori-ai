"""
In-memory interaction and frequency tracker for Deception Sensor.
Maintains sliding-window counts per IP to tag brute-force patterns.
"""

from collections import defaultdict
from datetime import UTC, datetime


class InteractionTracker:
    def __init__(self, window_seconds: int = 60, threshold: int = 3, max_tracked_ips: int = 10000):
        self.window_seconds = window_seconds
        self.threshold = threshold
        self.max_tracked_ips = max_tracked_ips
        # ip -> list of timestamps
        self.history: dict[str, list[datetime]] = defaultdict(list)

    def record_attempt(self, ip: str) -> tuple[int, bool]:
        """Record an attempt from IP.

        Returns (count_in_window, is_brute_force_suspected).
        """
        now = datetime.now(UTC)
        cutoff = now.timestamp() - self.window_seconds

        # Periodically evict stale IPs so history never grows without bound
        if len(self.history) >= self.max_tracked_ips:
            stale = [k for k, ts_list in self.history.items() if not ts_list or ts_list[-1].timestamp() < cutoff]
            for k in stale:
                self.history.pop(k, None)
            while len(self.history) >= self.max_tracked_ips:
                oldest = next(iter(self.history))
                self.history.pop(oldest, None)

        timestamps = [ts for ts in self.history[ip] if ts.timestamp() >= cutoff]
        timestamps.append(now)
        self.history[ip] = timestamps

        count = len(timestamps)
        is_brute = count >= self.threshold
        return count, is_brute

    def reset(self):
        """Reset history (useful for tests)."""
        self.history.clear()

