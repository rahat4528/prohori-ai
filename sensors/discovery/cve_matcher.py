"""
Prohori AI - CVE Matching & Enrichment Engine
Correlates identified service banners and port findings against cached CVE database.
Operates 100% offline using local NVD/CVE intelligence.
"""

import re
from typing import Any

from knowledge.data.curated_kb import CVE_DATABASE

_VERSION_PATTERNS: dict[str, re.Pattern[str]] = {
    "CVE-2021-44228": re.compile(r"\blog4j(?:[-/\s_]?core)?[-/\s_]?(?:v)?(2\.(?:[0-9]|1[0-4])(?:\.\d+)?)\b", re.IGNORECASE),
    "CVE-2023-38606": re.compile(r"\bopenssh[-_\s/]([78]\.\d+|9\.[0-5])(?:p\d+)?\b", re.IGNORECASE),
    "CVE-2022-22965": re.compile(r"\bspring[-_\s/]?(?:framework|boot|core|webmvc)?[-_\s/]?(5\.[0-2]\.\d+|5\.3\.(?:[0-9]|1[0-7]))\b", re.IGNORECASE),
    "CVE-2021-26855": re.compile(r"\bexchange[-_\s/]?(?:server[-_\s/]?)?(2013|2016|2019|15\.\d+)\b", re.IGNORECASE),
    "CVE-2024-21413": re.compile(r"\boutlook[-_\s/]?(?:2016|2019|2021|16\.0\.\d+)\b", re.IGNORECASE),
    "CVE-2023-46604": re.compile(r"\bactivemq[-_\s/]?(?:5\.(?:1[0-7]\.\d+|18\.[0-2]))\b", re.IGNORECASE),
    "CVE-2023-44487": re.compile(r"\b(?:http/2|h2c)\b", re.IGNORECASE),
    "CVE-2022-0847": re.compile(r"\blinux[-_\s/]+(?:kernel[-_\s/]+)?(5\.(?:[89]|1[0-6])\.\d+)\b", re.IGNORECASE),
}


class CVEMatcher:
    def __init__(self, cve_db: list[dict[str, Any]] | None = None):
        self.cve_db = cve_db or CVE_DATABASE

    def match_banner(self, banner: str, service: str = "", port: int = 0) -> list[dict[str, Any]]:
        """Identify possible, unverified CVE matches using strict version patterns on observed banners."""
        clean_banner = (banner or "").strip()
        if not clean_banner or clean_banner.lower() == "no banner observed":
            return []

        matches: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        banner_lower = clean_banner.lower()

        for cve in self.cve_db:
            cve_id = str(cve.get("cve_id", ""))
            if not cve_id or cve_id in seen_ids:
                continue

            pattern = _VERSION_PATTERNS.get(cve_id)
            if pattern and pattern.search(clean_banner):
                matches.append(self._format_match(cve, clean_banner))
                seen_ids.add(cve_id)
                continue

            # Explicit CVE ID present verbatim in observed banner
            if re.search(rf"\b{re.escape(cve_id.lower())}\b", banner_lower):
                matches.append(self._format_match(cve, clean_banner))
                seen_ids.add(cve_id)

        return matches

    def _format_match(self, cve: dict[str, Any], banner: str) -> dict[str, Any]:
        cvss = cve.get("cvss", 5.0)
        if cvss >= 9.0:
            severity = "critical"
        elif cvss >= 7.0:
            severity = "high"
        elif cvss >= 4.0:
            severity = "medium"
        else:
            severity = "low"

        return {
            "cve_id": cve["cve_id"],
            "name": cve["name"],
            "cvss": cvss,
            "severity": severity,
            "description": cve["description"],
            "mitigation": cve["mitigation"],
            "matched_banner": banner,
            "confidence": "possible_unverified",
            "verification_status": "banner_heuristic_only",
        }


cve_matcher = CVEMatcher()

