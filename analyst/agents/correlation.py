"""
Prohori AI - Correlation Agent
Links individual sensor events sharing common source IPs or campaign markers into high-level Incidents.
Generates attack chain progression timelines and bilingual incident summaries.
"""

import hashlib
import logging
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from typing import Any

logger = logging.getLogger("prohori.analyst.correlation")


def _parse_event_ts(raw_ts: Any) -> datetime | None:
    if isinstance(raw_ts, datetime):
        return raw_ts.replace(tzinfo=UTC) if raw_ts.tzinfo is None else raw_ts.astimezone(UTC)
    if not raw_ts:
        return None
    try:
        dt = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00"))
        return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    except ValueError:
        return None


class Incident:
    def __init__(self, incident_id: str, source_ip: str, events: list[dict[str, Any]], window_minutes: int = 60):
        self.incident_id = incident_id
        self.source_ip = source_ip
        self.window_minutes = window_minutes
        self.events = sorted(events, key=lambda e: str(e.get("ts", "")))
        self.technique_diversity, self.target_spread = self._compute_campaign_features()
        self.severity = self._compute_severity()
        self.summary_en, self.summary_bn = self._generate_bilingual_summary()

    def _compute_campaign_features(self) -> tuple[int, int]:
        distinct_techniques: set[str] = set()
        distinct_targets: set[str] = set()
        for ev in self.events:
            analyst = ev.get("analyst") or {}
            mitre = str(analyst.get("mitre_technique") or "").strip()
            ev_type = str(ev.get("type") or "").strip().lower()
            if mitre:
                distinct_techniques.add(mitre)
            elif ev_type:
                distinct_techniques.add(ev_type)
            details = ev.get("details") or {}
            target_marker = (
                details.get("path")
                or details.get("simulated_surface")
                or details.get("port")
                or details.get("target_host")
            )
            if target_marker is not None and str(target_marker).strip():
                distinct_targets.add(str(target_marker).strip())
        return len(distinct_techniques), len(distinct_targets)

    def _compute_severity(self) -> str:
        severities = [str(e.get("severity", "info")).lower() for e in self.events]
        if "critical" in severities or (self.technique_diversity >= 3 and "high" in severities) or len(self.events) >= 5:
            return "critical"
        if "high" in severities or self.technique_diversity >= 2 or self.target_spread >= 3 or len(self.events) >= 3:
            return "high"
        if "medium" in severities:
            return "medium"
        return "low"

    def _generate_bilingual_summary(self) -> tuple[str, str]:
        event_types = {str(e.get("type", "")) for e in self.events if e.get("type")}
        stages = []
        if any("recon" in t for t in event_types):
            stages.append("Reconnaissance (অনুসন্ধান)")
        if any("login" in t or "brute" in t for t in event_types):
            stages.append("Credential Access (অননুমোদিত প্রবেশ চেষ্টা)")
        if any("blocked" in t or "flood" in t for t in event_types):
            stages.append("Denial of Service (সার্ভিস অচল করার চেষ্টা)")

        stage_str = " ➔ ".join(stages) if stages else "Defensive Activity"

        summary_en = (
            f"Multi-stage attack campaign detected from IP {self.source_ip} comprising {len(self.events)} correlated events. "
            f"Observed kill chain: {stage_str}. Recommended action: Immediate perimeter block."
        )
        summary_bn = (
            f"আইপি {self.source_ip} থেকে {len(self.events)} টি সমন্বিত ঘটনার সমন্বয়ে একটি বহুমুখী সাইবার আক্রমণ শনাক্ত করা হয়েছে। "
            f"আক্রমণের ধাপসমূহ: {stage_str}। অবিলম্বে পেরিমিটার ফায়ারওয়ালে আইপি ব্লক করার সুপারিশ করা হচ্ছে।"
        )
        return summary_en, summary_bn

    def to_dict(self) -> dict[str, Any]:
        return {
            "incident_id": self.incident_id,
            "source_ip": self.source_ip,
            "severity": self.severity,
            "event_count": len(self.events),
            "events": self.events,
            "kill_chain_metrics": {
                "technique_diversity": self.technique_diversity,
                "target_spread": self.target_spread,
                "window_minutes": self.window_minutes,
            },
            "summary_en": self.summary_en,
            "summary_bn": self.summary_bn,
            "first_seen": self.events[0].get("ts") if self.events else None,
            "last_seen": self.events[-1].get("ts") if self.events else None,
        }


class CorrelationAgent:
    def correlate_events(
        self,
        events: list[dict[str, Any]],
        *,
        window_minutes: int = 60,
    ) -> list[dict[str, Any]]:
        """Correlate events by source IP and sliding campaign time window into structured incidents."""
        ip_groups: dict[str, list[dict[str, Any]]] = defaultdict(list)

        for event in events:
            details = event.get("details", {})
            ip = details.get("source_ip")
            if not ip:
                ip = details.get("target_host", "internal_lab")
            ip_groups[str(ip)].append(event)

        window_delta = timedelta(minutes=max(1, window_minutes))
        incidents = []
        for ip in sorted(ip_groups.keys()):
            sorted_group = sorted(ip_groups[ip], key=lambda e: str(e.get("ts", "")))
            clusters: list[list[dict[str, Any]]] = []
            for ev in sorted_group:
                ev_dt = _parse_event_ts(ev.get("ts"))
                if not clusters:
                    clusters.append([ev])
                    continue
                prev_dt = _parse_event_ts(clusters[-1][-1].get("ts"))
                if ev_dt is not None and prev_dt is not None and (ev_dt - prev_dt) > window_delta:
                    clusters.append([ev])
                else:
                    clusters[-1].append(ev)

            ip_digest = hashlib.sha256(str(ip).encode("utf-8")).hexdigest()[:6].upper()
            for idx, group_events in enumerate(clusters):
                has_urgent = any(e.get("severity") in ("high", "critical") for e in group_events)
                if len(group_events) >= 2 or has_urgent:
                    start_dt = _parse_event_ts(group_events[0].get("ts"))
                    bucket = start_dt.strftime("%Y%m%d%H") if start_dt else "2026"
                    suffix = f"-W{idx + 1}" if len(clusters) > 1 else ""
                    inc_id = f"INC-{bucket}-{ip_digest}{suffix}"
                    inc = Incident(inc_id, ip, group_events, window_minutes=window_minutes)
                    incidents.append(inc.to_dict())

        # Sort incidents highest severity first
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
        incidents.sort(key=lambda x: severity_order.get(x["severity"], 5))
        return incidents


correlation_agent = CorrelationAgent()

