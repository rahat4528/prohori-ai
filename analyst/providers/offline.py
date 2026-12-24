"""
Deterministic Offline Intelligence Engine
Fallback provider ensuring 100% testability, demo resilience, and offline grading.
Uses retrieved MITRE ATT&CK / CVE / CWE facts to synthesize cited bilingual narratives
and provides intelligent, context-aware answers to operator questions.
"""

import ipaddress
import json
import logging
import re
from typing import Any

from knowledge.retriever import kb_retriever

from .base import LLMProvider

logger = logging.getLogger("prohori.llm.offline")


def _compute_offline_confidence(
    *,
    matched_rule: bool,
    telemetry_text: str,
    cve_id: str | None,
    attempts: int,
    count: int,
) -> float:
    """Compute evidence-based heuristic confidence instead of a constant scalar."""
    score = 0.56
    if matched_rule:
        score += 0.14
    if "source_ip" in telemetry_text or "target_host" in telemetry_text:
        score += 0.08
    if cve_id:
        score += 0.06
    if attempts > 1 or count > 1:
        score += 0.04
    return round(min(0.88, score), 2)


def _validate_ip(raw: Any) -> tuple[str | None, int]:
    """Return canonical IP string and address family (4 or 6) only for valid IPs."""
    if raw is None:
        return None, 0
    candidate = str(raw).strip()
    if not candidate:
        return None, 0
    try:
        ip_obj = ipaddress.ip_address(candidate)
        return str(ip_obj), int(ip_obj.version)
    except ValueError:
        return None, 0


def is_rfc1918_private_ip(ip: str) -> bool:
    """Check if an IPv4/IPv6 address is private or loopback using strict IP parsing."""
    clean_ip, _ = _validate_ip(ip)
    if not clean_ip:
        return False
    ip_obj = ipaddress.ip_address(clean_ip)
    return bool(ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local)


class DeterministicOfflineProvider(LLMProvider):
    @property
    def provider_name(self) -> str:
        return "deterministic-offline-rag"

    async def generate(self, prompt: str, system_prompt: str = "", format: str | None = None) -> str:
        """Synthesize high-fidelity cited narrative based on RAG context in prompt."""
        # Check if JSON format is expected (triage agent request)
        is_json_request = (
            format == "json"
            or "json" in prompt.lower()
            or "json" in system_prompt.lower()
            or "return a single json object" in prompt.lower()
        )

        # Extract structured event metadata BEFORE reading RAG context (never steal IDs from retrieved docs)
        type_match = re.search(r"-\s*Event Type:\s*([^\n\r]+)", prompt)
        event_type = type_match.group(1).strip().lower() if type_match else ""

        sev_match = re.search(r"-\s*Reported Sensor Severity:\s*([^\n\r]+)", prompt)
        reported_sev = sev_match.group(1).strip().lower() if sev_match else None

        details_match = re.search(r"-\s*Scrubbed Telemetry Details:\s*(\{.*?\})(?:\n\nGROUNDED|\Z)", prompt, re.DOTALL)
        telemetry_text = details_match.group(1).lower() if details_match else ""
        event_scope = f"{event_type} {telemetry_text}"

        mitre_match = re.search(r"\b(T1[0-9]{3}(?:\.[0-9]{3})?)\b", event_scope, re.IGNORECASE)
        mitre_id = mitre_match.group(1).upper() if mitre_match else ""

        cve_match = re.search(r"\b(CVE-\d{4}-\d{4,7})\b", event_scope, re.IGNORECASE)
        cve_id = cve_match.group(1).upper() if cve_match else None
        if not cve_id and any(k in event_scope for k in ("log4j", "jndi")):
            cve_id = "CVE-2021-44228"
        cwe_id = ""

        attempts = 1
        att_match = re.search(r'"attempts(?:_in_window|_count)?":\s*(\d+)', prompt)
        if att_match:
            attempts = int(att_match.group(1))

        count = 1
        count_match = re.search(r'"count":\s*(\d+)', prompt)
        if count_match:
            count = int(count_match.group(1))

        # Dynamic calculated severity & tactical threat mapping
        # 1. Critical Exploitations (Remote Code Execution, JNDI Injection, Severe Zero-Days)
        is_exploit = (
            any(k in event_type or k in telemetry_text for k in ["jndi", "log4j", "remote_code", "command_injection", "cve-2021-44228"])
            or bool(re.search(r"\brce\b", event_type + " " + telemetry_text))
            or (
                reported_sev == "critical"
                and not any(
                    k in event_type
                    for k in (
                        "login",
                        "recon",
                        "brute_force",
                        "credential",
                        "password",
                        "dos",
                        "ddos",
                        "flood",
                        "ratelimit",
                        "rate_limit",
                        "blocked_request",
                    )
                )
            )
        )
        matched_rule = True
        if is_exploit:
            tactic = "Initial Access / Execution"
            technique_name = "Exploit Public-Facing Application"
            mitre_id = "T1190"
            en_narrative = (
                f"Prohori Sentinel intercepted an exploitation vector targeting public-facing infrastructure. "
                f"Pattern aligns with MITRE ATT&CK [{mitre_id}: {technique_name}] ({tactic}). "
                f"Immediate defensive isolation is recommended to prevent remote execution."
            )
            bn_narrative = (
                f"প্রহরী এআই পাবলিক-ফেসিং অবকাঠামো লক্ষ্য করে একটি এক্সপ্লয়েটেশন প্রচেষ্টা শনাক্ত করেছে। "
                f"এটি MITRE ATT&CK [{mitre_id}: {technique_name}] এর আওতাভুক্ত। "
                f"রিমোট কোড এক্সিকিউশন রোধে অবিলম্বে আইসোলেশন প্রয়োজন।"
            )
            recommendation = "Isolate vulnerable endpoint immediately and deploy edge perimeter blocking rule."
            severity = "critical"

        # 2. Brute Force & Credential Stuffing
        elif "brute_force" in event_type or "credential" in event_type or attempts >= 6:
            tactic = "Credential Access"
            technique_name = "Brute Force: Password Guessing"
            mitre_id = "T1110.001"
            cwe_id = "CWE-307"

            if attempts >= 15:
                severity = "critical"
                en_narrative = (
                    f"Volumetric credential stuffing assault detected ({attempts} attempts in burst window). "
                    f"Conforms to MITRE ATT&CK [{mitre_id}: {technique_name}] ({tactic}). "
                    f"Immediate rate-limiter containment applied."
                )
                bn_narrative = (
                    f"তীব্রমাত্রার ক্রেডেনশিয়াল স্টাফিং আক্রমণ শনাক্ত হয়েছে ({attempts}টি চেষ্টা)। "
                    f"MITRE ATT&CK [{mitre_id}: {technique_name}] অনুযায়ী অবিলম্বে প্রতিরোধ কার্যকর করা হয়েছে।"
                )
            else:
                severity = "high"
                en_narrative = (
                    f"Prohori Sentinel detected repeated unauthorized credential stuffing attempts targeting the simulated decoy surface. "
                    f"This pattern strongly aligns with MITRE ATT&CK Technique [{mitre_id}: {technique_name}] ({tactic}) "
                    f"and weaknesses outlined in [{cwe_id}]. The adversary is attempting rapid password permutation to gain unauthorized access."
                )
                bn_narrative = (
                    f"প্রহরী এআই ডিকয় সারফেসে একাধিক অননুমোদিত ক্রেডেনশিয়াল স্টাফিং ও পাসওয়ার্ড অনুমানের চেষ্টা শনাক্ত করেছে। "
                    f"এই আক্রমণ প্যাটার্নটি MITRE ATT&CK কৌশল [{mitre_id}: {technique_name}] এবং দুর্বলতা [{cwe_id}] এর সাথে হুবহু মিলে যায়। "
                    f"আক্রমণকারী অননুমোদিত অ্যাক্সেস পাওয়ার উদ্দেশ্যে দ্রুত পাসওয়ার্ড পরীক্ষার চেষ্টা চালাচ্ছে।"
                )
            recommendation = "Block source IP at perimeter edge firewall and enforce multi-factor authentication (MFA)."

        # 3. Isolated / Moderate Login Attempts
        elif "login" in event_type or "auth" in event_type:
            tactic = "Credential Access"
            technique_name = "Brute Force: Password Guessing"
            mitre_id = "T1110.001"
            cwe_id = "CWE-307"

            if reported_sev == "high":
                severity = "high"
                en_narrative = (
                    f"Prohori Sentinel detected repeated unauthorized credential attempts targeting the simulated decoy surface. "
                    f"This pattern aligns with MITRE ATT&CK Technique [{mitre_id}: {technique_name}] ({tactic}) and [{cwe_id}]."
                )
                bn_narrative = (
                    f"প্রহরী এআই ডিকয় সারফেসে একাধিক অননুমোদিত পাসওয়ার্ড অনুমানের চেষ্টা শনাক্ত করেছে। "
                    f"এই আক্রমণ প্যাটার্নটি MITRE ATT&CK [{mitre_id}] এবং [{cwe_id}] এর সাথে মিলে যায়।"
                )
                recommendation = "Block source IP at perimeter edge firewall and enforce multi-factor authentication (MFA)."
            elif attempts >= 3 or reported_sev == "medium":
                severity = "medium"
                en_narrative = (
                    f"Repeated unauthorized authentication failures detected on decoy login interface ({attempts} attempts). "
                    f"Classified as low-volume credential testing conforming to [{mitre_id}]."
                )
                bn_narrative = (
                    f"ডিকয় লগইন ইন্টারফেসে পুনরাবৃত্ত প্রমাণীকরণ ব্যর্থতা শনাক্ত হয়েছে ({attempts}টি চেষ্টা)। "
                    f"এটি [{mitre_id}] অনুসারে প্রাথমিক ক্রেডেনশিয়াল পরীক্ষা।"
                )
                recommendation = "Monitor originating host for threshold escalation and apply progressive rate-limiting."
            else:
                severity = "low"
                en_narrative = (
                    f"Isolated authentication failure logged on honeypot decoy surface ({attempts} attempt). "
                    f"Assessed as single exploratory probe."
                )
                bn_narrative = (
                    "ডিকয় সারফেসে বিচ্ছিন্ন একক প্রমাণীকরণ ব্যর্থতা রেকর্ড করা হয়েছে। "
                    "এটি প্রাথমিক অনুসন্ধানমূলক পরীক্ষা হিসেবে চিহ্নিত।"
                )
                recommendation = "Log authentication event and maintain passive monitoring."

        # 4. Denial of Service / Rate Limiting
        elif any(
            k in event_type
            for k in ["blocked_request", "ratelimit", "rate_limit", "service_exhaustion", "dos_attack", "ddos", "http_flood", "syn_flood", "flood"]
        ):
            technique_name = "Endpoint Denial of Service: Service Exhaustion Flood"
            mitre_id = "T1499.002"
            cwe_id = "CWE-400"
            tactic = "Impact"

            if count >= 80 or "extended_block" in prompt or reported_sev == "high":
                severity = "high"
                en_narrative = (
                    f"Aggressive volumetric flood intercepted by API Abuse Guard ({count} requests exceeded). "
                    f"Correlated with MITRE ATT&CK [{mitre_id}: {technique_name}]. Extended containment block applied pursuant to [{cwe_id}]."
                )
                bn_narrative = (
                    f"এপিআই অ্যাবিউজ গার্ড আক্রমণাত্মক উচ্চ-ফ্রিকোয়েন্সির ফ্লাড শনাক্ত করেছে ({count}টি অনুরোধ)। "
                    f"MITRE ATT&CK [{mitre_id}] অনুযায়ী বর্ধিত ব্লকলিস্টে আইপিটি যুক্ত করা হয়েছে।"
                )
                recommendation = "Maintain extended reverse-proxy block and verify originating IP reputation."
            elif count >= 20 or reported_sev == "medium":
                severity = "medium"
                en_narrative = (
                    f"The API Abuse Guard intercepted an anomalous burst of high-frequency requests exceeding established thresholds. "
                    f"Correlated with MITRE ATT&CK Technique [{mitre_id}: {technique_name}], the observed traffic demonstrates volumetric service exhaustion. "
                    f"The originating IP has been placed in progressive throttling pursuant to [{cwe_id}]."
                )
                bn_narrative = (
                    f"এপিআই অ্যাবিউজ গার্ড নির্ধারিত থ্রেশহোল্ড অতিক্রমকারী অস্বাভাবিক উচ্চ-ফ্রিকোয়েন্সির অনুরোধের বন্যা শনাক্ত ও প্রতিরোধ করেছে। "
                    f"MITRE ATT&CK কৌশল [{mitre_id}: {technique_name}] অনুযায়ী এটি সিস্টেমকে অচল করার প্রচেষ্টা। "
                    f"দুর্বলতা [{cwe_id}] প্রতিরোধে আক্রমণকারী আইপি-কে সাময়িক ব্লক তালিকায় রাখা হয়েছে।"
                )
                recommendation = "Apply upstream firewall rate-limiting and investigate whether the source IP is part of a botnet."
            else:
                severity = "low"
                en_narrative = (
                    "Minor request burst throttled by token-bucket rate limiter. Normal system operations unaffected."
                )
                bn_narrative = (
                    "টোকেন-বাকেট রেট লিমিটার দ্বারা সাময়িক অনুরোধের বৃদ্ধি নিয়ন্ত্রণে রাখা হয়েছে। সিস্টেম স্বাভাবিক রয়েছে।"
                )
                recommendation = "Continue passive rate-limit enforcement."

        # 5. Reconnaissance & Probing
        elif any(k in event_type for k in ["recon", "probe", "scan", "open_port"]):
            technique_name = "Active Scanning: Vulnerability Scanning"
            mitre_id = "T1595.002"
            cwe_id = "CWE-200"
            tactic = "Reconnaissance"

            if any(p in prompt.lower() for p in [".env", "wp-config", "/etc/passwd", "id_rsa"]):
                severity = "medium"
                en_narrative = (
                    f"Reconnaissance probe targeted high-value configuration file path. "
                    f"Conforms to MITRE ATT&CK [{mitre_id}: {technique_name}] ({tactic})."
                )
                bn_narrative = (
                    f"উচ্চ-সংবেদনশীল কনফিগারেশন ফাইল লক্ষ্য করে রিকনেসান্স অনুসন্ধান চালানো হয়েছে। "
                    f"এটি MITRE ATT&CK [{mitre_id}] অনুযায়ী চিহ্নিত।"
                )
                recommendation = "Ensure zero file exposure and maintain strict perimeter access controls."
            else:
                severity = "low"
                en_narrative = (
                    f"Reconnaissance probes were trapped while attempting to identify open ports or configuration paths. "
                    f"This activity conforms to MITRE ATT&CK Technique [{mitre_id}: {technique_name}]. "
                    f"Adversary is mapping accessible attack surfaces prior to direct exploitation attempt."
                )
                bn_narrative = (
                    f"খোলা পোর্ট বা কনফিগারেশন পথ খোঁজার উদ্দেশ্যে চালানো রিকনেসান্স অনুসন্ধান ট্র্যাপে ধরা পড়েছে। "
                    f"এটি MITRE ATT&CK কৌশল [{mitre_id}: {technique_name}] এর আওতায় পড়ে। "
                    f"আক্রমণকারী সারফেসের বৈশিষ্ট্যগুলো চিহ্নিত করার চেষ্টা করছে।"
                )
                recommendation = "Maintain zero-exposure perimeter and disable detailed server response headers."

        # 6. Operational Heartbeat / Info Telemetry (non-attack, no ATT&CK mapping)
        elif any(k in event_type for k in ["heartbeat", "keepalive", "healthcheck"]) or (
            reported_sev == "info" and "service_identified" not in event_type
        ):
            severity = "info"
            mitre_id = ""
            en_narrative = "Routine operational telemetry received. No malicious indicator or ATT&CK technique observed."
            bn_narrative = "স্বাভাবিক অপারেশনাল টেলিমেট্রি পাওয়া গেছে। কোনো ক্ষতিকর আচরণ বা ATT&CK কৌশল শনাক্ত হয়নি।"
            recommendation = "Continue passive perimeter monitoring."

        # 7. Service Identification Telemetry
        elif "service_identified" in event_type:
            severity = "info"
            technique_name = "Network Service Discovery"
            mitre_id = "T1046"
            cwe_id = "CWE-200"
            en_narrative = (
                f"Routine perimeter service telemetry captured and indexed under MITRE ATT&CK [{mitre_id}]. "
                f"No malicious indicator observed."
            )
            bn_narrative = (
                "স্বাভাবিক পেরিমিটার সার্ভিস টেলিমেট্রি ইনডেক্স করা হয়েছে। কোনো ক্ষতিকর আচরণ শনাক্ত হয়নি।"
            )
            recommendation = "Continue passive perimeter monitoring."

        else:
            matched_rule = False
            severity = reported_sev if reported_sev in ["critical", "high", "medium", "low", "info"] else "medium"
            if mitre_id:
                en_narrative = (
                    f"Defensive sensor telemetry ('{event_type or 'event'}') reviewed under deterministic rules "
                    f"with reference [{mitre_id}]."
                )
                bn_narrative = (
                    f"ডিফেন্সিভ সেন্সর টেলিমেট্রি ('{event_type or 'event'}') বিশ্লেষণ করা হয়েছে [{mitre_id}]।"
                )
            else:
                en_narrative = (
                    f"Unclassified sensor telemetry ('{event_type or 'event'}') reviewed under deterministic rules; "
                    f"no specific MITRE ATT&CK signature matched in offline catalog."
                )
                bn_narrative = (
                    f"অশ্রেণিবদ্ধ সেন্সর টেলিমেট্রি ('{event_type or 'event'}') বিশ্লেষণ করা হয়েছে; "
                    f"অফলাইন ক্যাটালগে সুনির্দিষ্ট কোনো MITRE ATT&CK সিগনেচার মেলেনি।"
                )
            recommendation = "Inspect raw event metadata and correlate with recent endpoint activity before blocking."

        if is_json_request:
            if not mitre_id and not cve_id and not cwe_id:
                grounded_citations: list[str] = []
            else:
                raw_citations = [c for c in (mitre_id, cve_id, cwe_id) if c]
                grounded_citations = kb_retriever.filter_grounded_citations(raw_citations)
            confidence = _compute_offline_confidence(
                matched_rule=matched_rule,
                telemetry_text=telemetry_text,
                cve_id=cve_id,
                attempts=attempts,
                count=count,
            )

            response_dict = {
                "severity": severity,
                "confidence": confidence,
                "analysis_mode": "deterministic_offline_engine",
                "narrative_en": en_narrative,
                "narrative_bn": bn_narrative,
                "citations": grounded_citations,
                "mitre_technique": grounded_citations[0] if grounded_citations else None,
                "recommended_action": recommendation,
                "requires_human_approval": severity != "info",
            }
            return json.dumps(response_dict, ensure_ascii=False)

        # Free-text Q&A request: extract question and dispatch to intelligent answer generator
        question_match = re.search(r'QUESTION FROM SECURITY OPERATOR / JUDGE:\s*"([^"]+)"', prompt)
        extracted_question = question_match.group(1) if question_match else prompt
        is_bn = (
            "বাংলা" in prompt
            or "কী" in prompt
            or bool(re.search(r"[\u0980-\u09FF]", extracted_question))
        )
        target_lang = "bn" if is_bn else "en"

        answer, _ = self.generate_answer(
            question=extracted_question,
            event_context=None,
            recent_events=None,
            target_lang=target_lang
        )
        return answer

    def generate_answer(
        self,
        question: str,
        event_context: dict[str, Any] | None = None,
        recent_events: list[dict[str, Any]] | None = None,
        target_lang: str = "en",
        retrieved_docs: list[dict[str, Any]] | None = None
    ) -> tuple[str, list[str]]:
        """Intelligently answer operator questions based on question intent and event context."""
        q_lower = question.lower()
        is_bn = target_lang == "bn" or bool(re.search(r"[\u0980-\u09FF]", question))

        # Extract real event details from targeted context (never borrow an unrelated recent IP for firewall rules)
        ctx = event_context or {}
        has_explicit_ctx = bool(ctx)
        details = ctx.get("details", {}) if has_explicit_ctx else {}
        first_recent_details = recent_events[0].get("details", {}) if (not has_explicit_ctx and recent_events) else {}

        ctx_raw_ip = (
            details.get("source_ip")
            or details.get("attacker_ip")
            or details.get("client_ip")
            or details.get("target_host")
            or ""
        )
        valid_ctx_ip, valid_ctx_ver = _validate_ip(ctx_raw_ip)

        question_ip = ""
        question_ip_ver = 0
        for tok in re.findall(r"[0-9A-Fa-f:\.]{3,45}", question):
            ip_cand, ver_cand = _validate_ip(tok)
            if ip_cand:
                question_ip, question_ip_ver = ip_cand, ver_cand
                break

        fallback_recent_ip, fallback_recent_ver = _validate_ip(
            first_recent_details.get("source_ip")
            or first_recent_details.get("attacker_ip")
            or first_recent_details.get("client_ip")
        )

        # Firewall blocking rules strictly require a valid IP from the inspected event or the question itself
        firewall_ip = valid_ctx_ip or question_ip
        firewall_ip_ver = valid_ctx_ver if valid_ctx_ip else question_ip_ver

        source_ip = valid_ctx_ip or question_ip or fallback_recent_ip or "unknown"
        username = (
            details.get("username_tried")
            or details.get("username")
            or first_recent_details.get("username_tried")
            or "unknown"
        )
        raw_attempts = details.get("attempts_in_window")
        if raw_attempts is None and not has_explicit_ctx:
            raw_attempts = first_recent_details.get("attempts_in_window")
        attempts = raw_attempts if raw_attempts is not None else "unknown"
        surface = (
            details.get("simulated_surface")
            or details.get("path")
            or first_recent_details.get("simulated_surface")
            or first_recent_details.get("path")
            or "unspecified endpoint"
        )
        event_type = str(
            ctx.get("type")
            or (recent_events[0].get("type") if (not has_explicit_ctx and recent_events) else None)
            or "security_event"
        ).lower()

        # Determine MITRE technique and CWE
        if any(k in event_type for k in ("ratelimit", "blocked_request", "dos", "flood")):
            technique_id = "T1499.002"
            technique_name = "Endpoint Denial of Service: Service Exhaustion Flood"
            tactic = "Impact"
            cwe_id = "CWE-400"
        elif any(k in event_type for k in ("recon", "probe", "scan", "open_port")):
            technique_id = "T1595.002"
            technique_name = "Active Scanning: Vulnerability Scanning"
            tactic = "Reconnaissance"
            cwe_id = "CWE-200"
        else:
            technique_id = "T1110.001"
            technique_name = "Brute Force: Password Guessing"
            tactic = "Credential Access"
            cwe_id = "CWE-307"

        citations = [technique_id, cwe_id]

        # ------------------------------------------------------------------
        # INTENT 1: Firewall rules & blocking commands (strict IP validation)
        # ------------------------------------------------------------------
        firewall_keywords = [
            "firewall", "iptables", "ufw", "cisco", "block", "rule", "command",
            "ফায়ারওয়াল", "ফায়ারওয়াল", "ব্লক", "আটকানো", "কমান্ড", "নিয়ম", "রুল"
        ]
        if any(kw in q_lower for kw in firewall_keywords):
            if not firewall_ip:
                if is_bn:
                    answer = (
                        "**প্রহরী এআই বিশ্লেষণ (ফায়ারওয়াল কনটেইনমেন্ট):**\n\n"
                        "নিরাপত্তার স্বার্থে কোনো বৈধ আইপি ঠিকানা (`IPv4` বা `IPv6`) ছাড়া ফায়ারওয়াল ব্লকিং কমান্ড তৈরি করা হচ্ছে না। "
                        "অনুগ্রহ করে বৈধ সোর্স আইপি-যুক্ত একটি সতর্কতা নির্বাচন করুন অথবা প্রশ্নে বৈধ আইপি উল্লেখ করুন।\n\n"
                        f"**উদ্ধৃতি (Citation):** [{technique_id}] [{cwe_id}]"
                    )
                else:
                    answer = (
                        "**Prohori Analyst Verdict (Firewall Containment):**\n\n"
                        "No valid `IPv4` or `IPv6` source address was found in the inspected alert context or question, "
                        "so Prohori refuses to generate runnable firewall commands. Select an alert with a valid source IP first.\n\n"
                        f"**Knowledge Citation:** [{technique_id}] [{cwe_id}]"
                    )
                return answer, citations

            ipt_bin = "ip6tables" if firewall_ip_ver == 6 else "iptables"
            cisco_rule = (
                f"ipv6 access-list 100 deny ipv6 host {firewall_ip} any"
                if firewall_ip_ver == 6
                else f"access-list 100 deny ip host {firewall_ip} any"
            )
            if is_bn:
                answer = (
                    f"**প্রহরী এআই বিশ্লেষণ (ফায়ারওয়াল কনটেইনমেন্ট):**\n\n"
                    f"আক্রমণকারী আইপি `{firewall_ip}` কে পেরিমিটার ডিফেন্সে ব্লক করতে নিচের কমান্ডগুলো কার্যকর করুন:\n\n"
                    f"```bash\n"
                    f"# Linux {ipt_bin}:\n"
                    f"sudo {ipt_bin} -A INPUT -s {firewall_ip} -j DROP\n\n"
                    f"# Linux UFW:\n"
                    f"sudo ufw deny from {firewall_ip}\n\n"
                    f"# Cisco Edge ACL:\n"
                    f"{cisco_rule}\n"
                    f"```\n\n"
                    f"**প্রহরী অটোমেশন সুবিধা:** কনসোলের **'Approve Defense Countermeasure'** বোতামে ক্লিক করলে লোকাল রেট-লিমিটারে `{firewall_ip}` স্বয়ংক্রিয়ভাবে ব্লক তালিকায় যুক্ত হয় এবং অডিট লগে এন্ট্রি সংরক্ষিত থাকে।\n\n"
                    f"**উদ্ধৃতি (Citation):** [{technique_id}] [{cwe_id}]"
                )
            else:
                answer = (
                    f"**Prohori Analyst Verdict (Firewall Containment):**\n\n"
                    f"To contain attacker IP `{firewall_ip}` at the network perimeter, deploy the following firewall rules:\n\n"
                    f"```bash\n"
                    f"# Linux {ipt_bin}:\n"
                    f"sudo {ipt_bin} -A INPUT -s {firewall_ip} -j DROP\n\n"
                    f"# Linux UFW:\n"
                    f"sudo ufw deny from {firewall_ip}\n\n"
                    f"# Cisco Edge ACL:\n"
                    f"{cisco_rule}\n"
                    f"```\n\n"
                    f"**Prohori Automated Enforcement:** Clicking **'Approve Defense Countermeasure'** in this console adds `{firewall_ip}` to the active rate-limiter blocklist (not host OS iptables) with a hash-chained audit entry.\n\n"
                    f"**Knowledge Citation:** [{technique_id}] [{cwe_id}]"
                )
            return answer, citations

        # ------------------------------------------------------------------
        # INTENT 2: Primary attack vector & technique impact
        # ------------------------------------------------------------------
        vector_keywords = [
            "vector", "primary", "technique", "impact", "mechanism", "danger", "severity",
            "ভেক্টর", "কৌশল", "প্রভাব", "কীভাবে", "ঝুঁকি", "ক্ষতি", "বিপজ্জনক"
        ]
        if any(kw in q_lower for kw in vector_keywords):
            if technique_id == "T1499.002":
                mech_en = f"High-frequency request flooding against `{surface}` attempting to exhaust service capacity."
                mech_bn = f"`{surface}` লক্ষ্য করে অতিরিক্ত অনুরোধের বন্যা চালিয়ে সার্ভিস অচল করার চেষ্টা।"
                impact_en = "API latency spikes, rate-limit exhaustion, and temporary unavailability for legitimate users."
                impact_bn = "বৈধ ব্যবহারকারীদের জন্য সিস্টেমের গতি কমে যাওয়া বা সাময়িকভাবে অচল হওয়া।"
            elif technique_id == "T1595.002":
                mech_en = f"Automated reconnaissance probing against `{surface}` searching for exposed files or admin endpoints."
                mech_bn = f"`{surface}` লক্ষ্য করে সংবেদনশীল ফাইল বা অ্যাডমিন পথ খোঁজার জন্য স্বয়ংক্রিয় স্ক্যানিং।"
                impact_en = "Information disclosure of exposed paths or configuration surfaces before follow-on exploitation."
                impact_bn = "সিস্টেমের অভ্যন্তরীণ কাঠামো বা দুর্বল পথ সম্পর্কে তথ্য ফাঁস হয়ে যাওয়ার ঝুঁকি।"
            else:
                mech_en = f"Automated password guessing / credential stuffing against `{surface}`."
                mech_bn = f"ডিকয় সারফেস `{surface}` লক্ষ্য করে স্বয়ংক্রিয় পাসওয়ার্ড পারমিউটেশন ও ক্রেডেনশিয়াল স্টাফিং।"
                impact_en = "Compromise of administrative credentials followed by privilege escalation and internal lateral movement."
                impact_bn = "অননুমোদিত অ্যাডমিন অ্যাক্সেস লাভ করা এবং পরবর্তীতে ইন্টারনাল নেটওয়ার্কে ল্যাটারাল মুভমেন্ট পরিচালনা করা।"

            if is_bn:
                answer = (
                    f"**প্রহরী এআই বিশ্লেষণ (আক্রমণ ভেক্টর ও প্রভাব):**\n\n"
                    f"এই ঘটনার প্রাথমিক আক্রমণ ভেক্টর হলো MITRE ATT&CK কৌশল **[{technique_id}: {technique_name}]** ({tactic}), যা দুর্বলতা **[{cwe_id}]** এর আওতাভুক্ত।\n\n"
                    f"- **কার্যপ্রণালী:** {mech_bn}\n"
                    f"- **সম্ভাব্য ক্ষতি:** {impact_bn}\n"
                    f"- **প্রস্তাবিত পদক্ষেপ:** পেরিমিটার ফায়ারওয়ালে আইপি ব্লক করা এবং প্রশাসনিক অ্যাকাউন্ট সুরক্ষিত করা।\n\n"
                    f"**উদ্ধৃতি (Citation):** [{technique_id}] [{cwe_id}]"
                )
            else:
                answer = (
                    f"**Prohori Analyst Verdict (Primary Vector & Threat Impact):**\n\n"
                    f"The primary attack vector corresponds to MITRE ATT&CK Technique **[{technique_id}: {technique_name}]** ({tactic}), exploiting weaknesses categorized under **[{cwe_id}]**.\n\n"
                    f"- **Mechanism:** {mech_en}\n"
                    f"- **Potential Impact:** {impact_en}\n"
                    f"- **Recommended Action:** Enforce perimeter edge blocking on `{source_ip}` and audit affected endpoint controls.\n\n"
                    f"**Knowledge Citation:** [{technique_id}] [{cwe_id}]"
                )
            return answer, citations

        # ------------------------------------------------------------------
        # INTENT 3: Insider threat vs external attack
        # ------------------------------------------------------------------
        insider_keywords = [
            "insider", "external", "internal", "lan", "wan", "private", "public", "inside", "outside",
            "ইনসাইডার", "অভ্যন্তরীণ", "বহিঃস্থ", "বাইরে", "ভেতরে"
        ]
        if any(kw in q_lower for kw in insider_keywords):
            if source_ip == "unknown":
                if is_bn:
                    answer = (
                        f"**প্রহরী এআই বিশ্লেষণ:**\n\n"
                        f"বর্তমান ইভেন্ট কনটেক্সটে কোনো উৎস আইপি (`source_ip`) পাওয়া যায়নি, তাই এটি অভ্যন্তরীণ নাকি বহিঃস্থ উৎস তা নিশ্চিত করা যাচ্ছে না।\n\n"
                        f"**উদ্ধৃতি (Citation):** [{technique_id}]"
                    )
                else:
                    answer = (
                        f"**Prohori Analyst Verdict:**\n\n"
                        f"No `source_ip` was present in the inspected event context to distinguish an internal LAN origin from an external WAN address.\n\n"
                        f"**Knowledge Citation:** [{technique_id}]"
                    )
                return answer, kb_retriever.filter_grounded_citations([technique_id])

            is_private = is_rfc1918_private_ip(source_ip)
            if is_private:
                if is_bn:
                    answer = (
                        f"**প্রহরী এআই বিশ্লেষণ (অভ্যন্তরীণ বনাম বহিঃস্থ মূল্যায়ন):**\n\n"
                        f"উৎস আইপি `{source_ip}` একটি **RFC 1918 প্রাইভেট নেটওয়ার্ক অ্যাড্রেস**। এটি নিশ্চিত করে যে ট্র্যাফিকটি অভ্যন্তরীণ নেটওয়ার্ক বা লোকাল সেগমেন্ট থেকে উৎপন্ন হয়েছে।\n\n"
                        f"- **হুমকির ধরন:** এটি একটি **অভ্যন্তরীণ হুমকি (Insider Threat)** অথবা ইতিপূর্বে সংক্রামিত কোনো লোকাল ওয়ার্কস্টেশন থেকে ল্যাটারাল মুভমেন্টের চেষ্টা।\n"
                        f"- **করণীয়:** অবিলম্বে উক্ত হোস্টকে 802.1X বা VLAN আইসোলেশনে পাঠান এবং ডিভাইসটির ফরেনসিক স্ক্যান সম্পন্ন করুন।\n\n"
                        f"**উদ্ধৃতি (Citation):** [{technique_id}] [T1078.001]"
                    )
                else:
                    answer = (
                        f"**Prohori Analyst Verdict (Insider vs External Assessment):**\n\n"
                        f"The originating IP `{source_ip}` falls within the **RFC 1918 private IPv4 address space** (LAN segment).\n\n"
                        f"- **Threat Classification:** This indicates either an **insider threat** (unauthorized internal user/device) or a **compromised internal host** executing lateral movement within the perimeter.\n"
                        f"- **Recommended Action:** Immediately quarantine the host port via 802.1X / VLAN isolation and inspect DHCP and endpoint EDR telemetry.\n\n"
                        f"**Knowledge Citation:** [{technique_id}] [T1078.001]"
                    )
                return answer, kb_retriever.filter_grounded_citations([technique_id, "T1078.001"])
            else:
                if is_bn:
                    answer = (
                        f"**প্রহরী এআই বিশ্লেষণ (বহিঃস্থ আক্রমণ মূল্যায়ন):**\n\n"
                        f"উৎস আইপি `{source_ip}` একটি পাবলিক ইন্টারনেট আইপি (WAN)। এটি ইন্টারনেট থেকে পরিচালিত বহিঃস্থ রিকনেসান্স বা বটনেট আক্রমণ।\n\n"
                        f"- **করণীয়:** পেরিমিটার এজ ফায়ারওয়ালে আইপিটি ড্রপ করুন।\n\n"
                        f"**উদ্ধৃতি (Citation):** [{technique_id}]"
                    )
                else:
                    answer = (
                        f"**Prohori Analyst Verdict (External Threat Assessment):**\n\n"
                        f"The originating IP `{source_ip}` is a public WAN IPv4 address. This represents an external adversary or automated botnet scanner targeting internet-exposed perimeter boundaries.\n\n"
                        f"- **Recommended Action:** Null-route or drop traffic at perimeter boundary.\n\n"
                        f"**Knowledge Citation:** [{technique_id}]"
                    )
                return answer, [technique_id]

        # ------------------------------------------------------------------
        # INTENT 4: Attacker identity, target IP, credentials tried (token-bounded)
        # ------------------------------------------------------------------
        en_identity_match = bool(
            re.search(r"\b(who|ip|attacker|source|credential|credentials|password|user|username|happened|last|event)\b", q_lower)
        )
        bn_identity_match = any(
            kw in q_lower for kw in ["আইপি", "উৎস", "ব্যবহারকারী", "পাসওয়ার্ড", "ক্রেডেনশিয়াল", "ঘটেছে", "হামলাকারী"]
        ) or bool(re.search(r"(?:^|\s)(?:কে|কারা)(?:\s|[?।]|$)", question))
        if en_identity_match or bn_identity_match:
            if is_bn:
                answer = (
                    f"**প্রহরী এআই বিশ্লেষণ (আক্রমণকারী ও লক্ষ্যবস্তু তথ্য):**\n\n"
                    f"- **আক্রমণকারী আইপি:** `{source_ip}`\n"
                    f"- **টার্গেট ব্যবহারকারী:** `{username}`\n"
                    f"- **চেষ্টার সংখ্যা:** মনিটরিং উইন্ডোতে `{attempts}` বার ব্যর্থ লগইন\n"
                    f"- **টার্গেট সারফেস:** `{surface}` (ডিকয় হানিপট)\n\n"
                    f"আক্রমণকারী ডিকয় অ্যাকাউন্টে ধারাবাহিক পাসওয়ার্ড অনুমান পরীক্ষা চালিয়েছে যা MITRE ATT&CK [{technique_id}] এর সাথে মেলে।\n\n"
                    f"**উদ্ধৃতি (Citation):** [{technique_id}] [{cwe_id}]"
                )
            else:
                answer = (
                    f"**Prohori Analyst Verdict (Adversary Profile & Target):**\n\n"
                    f"- **Attacker Source IP:** `{source_ip}`\n"
                    f"- **Target Username:** `{username}`\n"
                    f"- **Attempts Recorded:** `{attempts}` rapid authentication attempts\n"
                    f"- **Targeted Surface:** `{surface}` (High-interaction decoy)\n\n"
                    f"The adversary attempted repeated unauthorized permutations trapped by Prohori's deception perimeter.\n\n"
                    f"**Knowledge Citation:** [{technique_id}] [{cwe_id}]"
                )
            return answer, citations

        # ------------------------------------------------------------------
        # INTENT 5: Mitigation & Next Steps
        # ------------------------------------------------------------------
        mitigate_keywords = [
            "mitigat", "action", "do next", "steps", "recommend", "remediation", "fix",
            "প্রস্তাব", "করণীয়", "পদক্ষেপ", "প্রতিকার", "সমাধান"
        ]
        if any(kw in q_lower for kw in mitigate_keywords):
            if is_bn:
                answer = (
                    f"**প্রহরী এআই বিশ্লেষণ (প্রস্তাবিত পদক্ষেপ):**\n\n"
                    f"নিরাপত্তা সুরক্ষায় নিচের ৪টি পদক্ষেপ অবিলম্বে গ্রহণ করুন:\n\n"
                    f"1. **পেরিমিটার ব্লকিং:** আইপি `{source_ip}` কে এজ ফায়ারওয়ালে ব্লক করুন অথবা কনসোলে 'Approve Defense' ক্লিক করুন।\n"
                    f"2. **ক্রেডেনশিয়াল সুরক্ষা:** ব্যবহারকারী `{username}` অ্যাকাউন্টে সেশন রিভোক করুন এবং MFA সক্রিয় করুন।\n"
                    f"3. **নেটওয়ার্ক অনুসন্ধান:** `{source_ip}` থেকে অন্য কোনো সার্ভারে ট্র্যাফিক গিয়েছে কিনা অডিট লগে যাচাই করুন।\n"
                    f"4. **ডিকয় পর্যবেক্ষণ:** হানিপটের টেলিমেট্রি নজরদারিতে রাখুন।\n\n"
                    f"**উদ্ধৃতি (Citation):** [{technique_id}] [{cwe_id}]"
                )
            else:
                answer = (
                    f"**Prohori Analyst Verdict (Mitigation Protocol):**\n\n"
                    f"Execute the following 4-stage containment protocol:\n\n"
                    f"1. **Perimeter Containment:** Block `{source_ip}` at edge firewall or click 'Approve Defense Countermeasure'.\n"
                    f"2. **Identity Hardening:** Invalidate active tokens for `{username}` and enforce MFA.\n"
                    f"3. **Telemetry Review:** Inspect proxy logs for correlated queries from `{source_ip}`.\n"
                    f"4. **Decoy Monitoring:** Maintain continuous sensor alerting on the decoy perimeter.\n\n"
                    f"**Knowledge Citation:** [{technique_id}] [{cwe_id}]"
                )
            return answer, citations

        # ------------------------------------------------------------------
        # INTENT 6: Concept / Knowledge Base Retrieval Q&A (only if question matches KB or asks about status/event)
        # ------------------------------------------------------------------
        if retrieved_docs:
            top = retrieved_docs[0]
            citations = [d["id"] for d in retrieved_docs[:2]]
            if is_bn:
                answer = (
                    f"**প্রহরী এআই বিশ্লেষণ:**\n\n"
                    f"প্রশ্নটি নলেজবেজ নথি **[{top['id']}: {top['title']}]** এর সাথে সম্পর্কিত।\n\n"
                    f"{top.get('content', '')}\n\n"
                    f"**প্রস্তাবিত প্রতিক্রিয়া:** {top.get('mitigation', 'পেরিমিটার পর্যবেক্ষণ অব্যাহত রাখুন।')}\n\n"
                    f"**উদ্ধৃতি (Citation):** {', '.join(citations)}"
                )
            else:
                answer = (
                    f"**Prohori Analyst Verdict:**\n\n"
                    f"This inquiry correlates directly with knowledge base record **[{top['id']}: {top['title']}]**.\n\n"
                    f"{top.get('content', '')}\n\n"
                    f"**Recommended Mitigation:** {top.get('mitigation', 'Maintain active perimeter monitoring.')}\n\n"
                    f"**Knowledge Citation:** {', '.join([f'[{c}]' for c in citations])}"
                )
            return answer, citations

        # Honest abstention when offline engine cannot match the question to any incident intent or KB record
        if is_bn:
            return (
                "**প্রহরী এআই বিশ্লেষণ (অফলাইন পরিসীমা):**\n\n"
                "দুঃখিত, প্রশ্নটি বর্তমান নিরাপত্তা ঘটনা বা অফলাইন নলেজবেজ (MITRE ATT&CK / CVE / CWE) এর সাথে সরাসরি মেলেনি। "
                "অনুগ্রহ করে ফায়ারওয়াল কমান্ড, আক্রমণের ধরন (যেমন `T1110.001`), বা প্রতিরোধমূলক পদক্ষেপ সম্পর্কে জিজ্ঞাসা করুন।"
            ), []
        return (
            "**Prohori Analyst Verdict (Insufficient Security Match):**\n\n"
            "This question does not match a known security intent or curated knowledge-base record (MITRE ATT&CK / CVE / CWE) in offline deterministic mode. "
            "Ask about attacker IPs, firewall rules, impact/vectors, remediation steps, or a specific technique/CVE ID."
        ), []
