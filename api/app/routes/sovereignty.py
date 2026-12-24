"""
FastAPI Routes for Data Sovereignty, Local LLM Mode, and Immutable Audit Log
"""

import ipaddress
import os
from collections import Counter
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from analyst.agents.triage import triage_agent
from analyst.ask import analyst_assistant
from analyst.providers import SOVEREIGNTY_STATE, refresh_all_providers, set_sovereignty_mode
from sensors.ip_utils import extract_client_ip

from ..audit import (
    AuditEntryResponse,
    AuditRecordModel,
    record_audit_entry,
    verify_audit_chain,
)
from ..auth import verify_api_key
from ..connection_mgr import ws_manager
from ..database import get_db
from ..db_models import BlockedIPRecord, EventRecord, IncidentRecord, SystemSettingRecord
from ..network_discovery import is_lan_scan_enabled

if TYPE_CHECKING:
    from sensors.ratelimiter.limiter import SlidingWindowRateLimiter

default_limiter: "SlidingWindowRateLimiter | None"
try:
    from sensors.ratelimiter.limiter import default_limiter as _limiter
    default_limiter = _limiter
except ImportError:
    default_limiter = None

router = APIRouter(tags=["Data Sovereignty & Audit"])

AllowedActionType = Literal[
    "FIREWALL_BLOCK_IP",
    "PERIMETER_FIREWALL_DROP",
    "RATE_LIMIT_DENY",
    "THROTTLE_RATE_LIMIT",
    "ROTATE_DECEPTION_DECOY",
    "QUARANTINE_HOST",
    "DROP",
]


def _parse_ip_target(raw_target: str) -> str | None:
    """Strictly validate target as a literal IPv4/IPv6 address (returns normalized IP or None)."""
    try:
        return str(ipaddress.ip_address(raw_target.strip()))
    except ValueError:
        return None


class ApproveActionRequest(BaseModel):
    action_id: str = Field(..., min_length=1, max_length=100, description="Action ID to approve")
    target: str = Field(..., min_length=1, max_length=200, description="Target IP or resource")
    action_type: AllowedActionType = Field(..., description="Validated defensive action classification")
    operator_id: str = Field(default="operator", min_length=1, max_length=100, description="Optional client label (overridden by verified principal)")
    ttl_seconds: int | None = Field(default=3600, ge=60, le=2592000, description="Optional block duration in seconds (default 1h)")


class ToggleSovereigntyRequest(BaseModel):
    mode: str = Field(..., pattern="^(local|cloud)$", description="'local' for zero-cloud sovereignty or 'cloud' for external API")


@router.get("/audit", response_model=list[AuditEntryResponse], summary="Retrieve immutable audit log")
async def get_audit_trail(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    action_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Retrieve append-only audit trail of all AI analyst verdicts, RAG retrievals,

    and human countermeasure approvals.
    """
    stmt = select(AuditRecordModel)
    if action_type:
        stmt = stmt.where(AuditRecordModel.action_type == action_type)
    stmt = stmt.order_by(desc(AuditRecordModel.ts)).limit(limit).offset(offset)

    result = await db.execute(stmt)
    records = result.scalars().all()

    return [
        AuditEntryResponse(
            id=r.id,
            ts=r.ts,
            action_type=r.action_type,
            actor=r.actor,
            input_event_id=r.input_event_id,
            model_used=r.model_used,
            citations=r.citations or [],
            verdict=r.verdict or {},
            human_approved=r.human_approved,
            operator_id=r.operator_id,
            prev_hash=r.prev_hash,
            entry_hash=r.entry_hash,
        )
        for r in records
    ]


def _utc_aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


@router.get("/audit/handover", summary="Generate deterministic EN/BN shift handover report from real DB telemetry")
async def get_shift_handover_report(
    hours: int = Query(12, ge=1, le=720, description="Lookback window in hours"),
    lang: Literal["en", "bn"] = Query("en", description="Report summary language ('en' or 'bn')"),
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Build a printable, fully offline shift handover summary grounded strictly in database rows."""
    window_end = datetime.now(UTC)
    window_start = window_end - timedelta(hours=hours)

    all_events = (await db.execute(select(EventRecord).order_by(desc(EventRecord.ts)))).scalars().all()
    window_events = [
        ev for ev in all_events if (_utc_aware(ev.ts) or window_end) >= window_start
    ]

    sev_counts: dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    blocked_count = 0
    ip_counter: Counter[str] = Counter()
    for ev in window_events:
        sev_key = str(ev.severity or "medium").lower()
        sev_counts[sev_key] = sev_counts.get(sev_key, 0) + 1
        if ev.type == "blocked_request":
            blocked_count += 1
        details = ev.details if isinstance(ev.details, dict) else {}
        src_ip = str(details.get("source_ip") or "").strip()
        if src_ip and src_ip.lower() != "unknown":
            ip_counter[src_ip] += 1

    top_source_ips = [{"ip": ip, "count": cnt} for ip, cnt in ip_counter.most_common(5)]

    all_incidents = (await db.execute(select(IncidentRecord))).scalars().all()
    incidents_opened = 0
    incidents_resolved = 0
    incidents_active = 0
    for inc in all_incidents:
        created_utc = _utc_aware(inc.created_at)
        updated_utc = _utc_aware(inc.updated_at)
        if created_utc and created_utc >= window_start:
            incidents_opened += 1
        if inc.status == "RESOLVED" and updated_utc and updated_utc >= window_start:
            incidents_resolved += 1
        if inc.status in ("ACTIVE", "CONTAINED"):
            incidents_active += 1

    all_audit = (
        await db.execute(select(AuditRecordModel).order_by(desc(AuditRecordModel.ts)))
    ).scalars().all()
    window_audit = [
        row for row in all_audit if (_utc_aware(row.ts) or window_end) >= window_start
    ]
    approval_rows = [row for row in window_audit if row.action_type == "COUNTERMEASURE_APPROVED"]
    approvers = sorted(
        {str(row.operator_id or row.actor or "unknown") for row in approval_rows}
    )
    recent_approvals: list[dict[str, Any]] = []
    for row in approval_rows[:10]:
        verdict = row.verdict if isinstance(row.verdict, dict) else {}
        row_ts = _utc_aware(row.ts)
        recent_approvals.append({
            "id": str(row.id),
            "ts": row_ts.isoformat() if row_ts else None,
            "actor": row.actor,
            "operator_id": row.operator_id,
            "action_type": verdict.get("action_type") or row.action_type,
            "target": verdict.get("target") or "unknown",
            "decision": verdict.get("decision") or "APPROVED",
        })

    net_summary = ws_manager.get_network_summary()
    all_devices = net_summary.get("devices", []) if isinstance(net_summary, dict) else []
    attention_devices = [
        {
            "device_name": d.get("device_name") or "unknown",
            "ip_address": d.get("ip_address") or "unknown",
            "risk_level": d.get("risk_level") or "low",
            "is_vulnerable": bool(d.get("is_vulnerable")),
            "active_incident_id": d.get("active_incident_id"),
        }
        for d in all_devices
        if d.get("risk_level") in ("critical", "high")
        or d.get("is_vulnerable")
        or d.get("active_incident_id")
    ]

    chain_status = await verify_audit_chain(db)
    provider_name = (
        triage_agent.provider.provider_name
        if hasattr(triage_agent, "provider")
        else os.getenv("LLM_PROVIDER", "offline")
    )
    sovereignty_mode = (
        "BANGLADESH_ON_PREM_ONLY" if SOVEREIGNTY_STATE["local_mode"] else "CLOUD_HYBRID"
    )
    total_events = len(window_events)
    chain_label_en = "VERIFIED" if chain_status.get("valid") else "INTEGRITY_ALERT"
    chain_label_bn = "যাচাইকৃত (অক্ষুণ্ণ)" if chain_status.get("valid") else "সতর্কতা (চেইন অসঙ্গতি)"

    top_ip_text_en = (
        ", ".join(f"{item['ip']} ({item['count']})" for item in top_source_ips)
        if top_source_ips
        else "none recorded"
    )
    top_ip_text_bn = (
        ", ".join(f"{item['ip']} ({item['count']})" for item in top_source_ips)
        if top_source_ips
        else "কোনোটি রেকর্ড হয়নি"
    )
    approver_text_en = ", ".join(approvers) if approvers else "none"
    approver_text_bn = ", ".join(approvers) if approvers else "কেউ না"

    if total_events == 0 and len(approval_rows) == 0 and incidents_opened == 0:
        summary_en = (
            f"Quiet shift ({hours}h window): 0 security events, 0 blocked requests, and 0 approvals recorded. "
            f"{len(attention_devices)} device(s) flagged for attention. Audit chain status: {chain_label_en}."
        )
        summary_bn = (
            f"শান্ত শিফট ({hours} ঘণ্টা): ০টি নিরাপত্তা ঘটনা, ০টি ব্লকড রিকোয়েস্ট এবং ০টি অনুমোদন রেকর্ড হয়েছে। "
            f"{len(attention_devices)}টি ডিভাইসে নজরদারি প্রয়োজন। অডিট চেইন অবস্থা: {chain_label_bn}।"
        )
    else:
        summary_en = (
            f"Last {hours}h summary: {total_events} event(s) detected "
            f"({sev_counts['critical']} critical, {sev_counts['high']} high), "
            f"{blocked_count} request(s) blocked. "
            f"Incidents: {incidents_opened} opened, {incidents_resolved} resolved, {incidents_active} still active. "
            f"Approvals: {len(approval_rows)} by [{approver_text_en}]. "
            f"Top source IPs: {top_ip_text_en}. "
            f"Devices needing attention: {len(attention_devices)}. "
            f"Audit chain: {chain_label_en} ({chain_status.get('checked_entries', 0)} checked)."
        )
        summary_bn = (
            f"গত {hours} ঘণ্টার সারসংক্ষেপ: মোট {total_events}টি ঘটনা শনাক্ত হয়েছে "
            f"(জরুরি {sev_counts['critical']}, উচ্চ {sev_counts['high']}), "
            f"{blocked_count}টি রিকোয়েস্ট ব্লক হয়েছে। "
            f"ইনসিডেন্ট: {incidents_opened}টি খোলা হয়েছে, {incidents_resolved}টি সমাধান হয়েছে, {incidents_active}টি সক্রিয়। "
            f"অনুমোদন: {len(approval_rows)}টি (অনুমোদনকারী: {approver_text_bn})। "
            f"শীর্ষ উৎস আইপি: {top_ip_text_bn}। "
            f"নজরদারিযোগ্য ডিভাইস: {len(attention_devices)}টি। "
            f"অডিট চেইন: {chain_label_bn} ({chain_status.get('checked_entries', 0)}টি যাচাইকৃত)।"
        )

    printable_lines = (
        [
            f"PROHORI AI — SHIFT HANDOVER REPORT ({hours}h Window)",
            f"Generated: {window_end.isoformat()}",
            f"Period: {window_start.isoformat()} -> {window_end.isoformat()}",
            f"Sovereignty Mode: {sovereignty_mode} | Engine: {provider_name}",
            f"Audit Chain: {chain_label_en} ({chain_status.get('checked_entries', 0)}/{chain_status.get('total_entries', 0)} verified)",
            "",
            f"Events Detected: {total_events} (Critical: {sev_counts['critical']}, High: {sev_counts['high']}, Medium: {sev_counts['medium']}, Low: {sev_counts['low']}, Info: {sev_counts['info']})",
            f"Requests Blocked: {blocked_count}",
            f"Incidents Opened / Resolved / Active: {incidents_opened} / {incidents_resolved} / {incidents_active}",
            f"Countermeasure Approvals: {len(approval_rows)} (Operators: {approver_text_en})",
            f"Top Source IPs: {top_ip_text_en}",
            f"Devices Needing Attention: {len(attention_devices)}",
            "",
            summary_en,
        ]
        if lang == "en"
        else [
            f"প্রহরী এআই — শিফট হ্যান্ডওভার প্রতিবেদন ({hours} ঘণ্টা)",
            f"তৈরির সময়: {window_end.isoformat()}",
            f"সময়কাল: {window_start.isoformat()} -> {window_end.isoformat()}",
            f"সার্বভৌমত্ব মোড: {sovereignty_mode} | ইঞ্জিন: {provider_name}",
            f"অডিট চেইন: {chain_label_bn} ({chain_status.get('checked_entries', 0)}/{chain_status.get('total_entries', 0)} যাচাইকৃত)",
            "",
            f"শনাক্তকৃত ঘটনা: {total_events} (জরুরি: {sev_counts['critical']}, উচ্চ: {sev_counts['high']}, মাঝারি: {sev_counts['medium']}, নিম্ন: {sev_counts['low']}, তথ্য: {sev_counts['info']})",
            f"ব্লকড রিকোয়েস্ট: {blocked_count}",
            f"ইনসিডেন্ট খোলা / সমাধান / সক্রিয়: {incidents_opened} / {incidents_resolved} / {incidents_active}",
            f"প্রতিরক্ষা অনুমোদন: {len(approval_rows)} (অপারেটর: {approver_text_bn})",
            f"শীর্ষ উৎস আইপি: {top_ip_text_bn}",
            f"নজরদারিযোগ্য ডিভাইস: {len(attention_devices)}",
            "",
            summary_bn,
        ]
    )

    return {
        "generated_at": window_end.isoformat(),
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "hours": hours,
        "lang": lang,
        "is_empty": total_events == 0 and len(approval_rows) == 0 and incidents_opened == 0,
        "events": {
            "total": total_events,
            "blocked_requests": blocked_count,
            "by_severity": sev_counts,
            "top_source_ips": top_source_ips,
        },
        "incidents": {
            "opened_in_window": incidents_opened,
            "resolved_in_window": incidents_resolved,
            "active_open": incidents_active,
        },
        "approvals": {
            "total": len(approval_rows),
            "approvers": approvers,
            "recent": recent_approvals,
        },
        "devices_needing_attention": {
            "count": len(attention_devices),
            "devices": attention_devices[:10],
        },
        "sovereignty": {
            "mode": sovereignty_mode,
            "cloud_egress_blocked": bool(SOVEREIGNTY_STATE["cloud_egress_blocked"]),
            "active_llm_backend": provider_name,
        },
        "audit_chain": chain_status,
        "summary_en": summary_en,
        "summary_bn": summary_bn,
        "summary": summary_bn if lang == "bn" else summary_en,
        "printable_text": "\n".join(printable_lines),
    }


@router.get("/audit/verify", summary="Verify SHA-256 hash-chain integrity of audit log")
async def verify_audit_integrity(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Verify append-only SHA-256 hash chain continuity across persisted audit log records."""
    return await verify_audit_chain(db)


@router.post("/audit/approve", summary="Human-in-the-Loop Countermeasure Approval")
async def approve_countermeasure(
    payload: ApproveActionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    operator_principal: str = Depends(verify_api_key),
):
    """Approve and record a defensive countermeasure into the audit trail.

    Validates IP targets with ipaddress, enforces containment honestly if the rate limiter is active,
    and binds the recorded operator identity strictly to the authenticated principal.
    """
    caller_ip = extract_client_ip(request, default_host="127.0.0.1")
    raw_target = payload.target.strip()
    validated_ip = _parse_ip_target(raw_target)
    ip_required_actions = {
        "FIREWALL_BLOCK_IP",
        "PERIMETER_FIREWALL_DROP",
        "RATE_LIMIT_DENY",
        "THROTTLE_RATE_LIMIT",
        "DROP",
    }
    if payload.action_type in ip_required_actions and validated_ip is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Invalid IP address target '{raw_target}' for action '{payload.action_type}'.",
        )
    target = validated_ip or raw_target

    if validated_ip:
        ip_obj = ipaddress.ip_address(validated_ip)
        is_special_protected = bool(
            ip_obj.is_loopback
            or ip_obj.is_unspecified
            or ip_obj.is_multicast
            or ip_obj.is_link_local
            or str(ip_obj) == "255.255.255.255"
        )
        if is_special_protected and os.getenv("ALLOW_SELF_BLOCK", "false").lower() != "true":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Safety refusal: cannot block loopback, broadcast, multicast, or special-use IP '{target}'.",
            )
        try:
            from ..network_discovery import get_default_gateway_ip

            gw_ip = get_default_gateway_ip()
            if gw_ip and validated_ip == gw_ip and os.getenv("ALLOW_SELF_BLOCK", "false").lower() != "true":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Safety refusal: cannot block default gateway router IP '{target}'.",
                )
        except HTTPException:
            raise
        except Exception:
            pass

    if (
        default_limiter
        and validated_ip
        and default_limiter.is_allowlisted(validated_ip)
    ) or (
        validated_ip
        and validated_ip == caller_ip
        and caller_ip not in ("testclient",)
        and os.getenv("ALLOW_SELF_BLOCK", "false").lower() != "true"
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Safety refusal: cannot block protected operator/allowlisted IP '{target}'."
        )

    expires_at_dt: datetime | None = (
        datetime.now(UTC) + timedelta(seconds=payload.ttl_seconds)
        if payload.ttl_seconds
        else None
    )

    enforced = False
    if validated_ip and default_limiter is not None:
        added = default_limiter.add_to_denylist(validated_ip, ttl_seconds=payload.ttl_seconds)
        if not added:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Safety refusal: target '{target}' is in protected allowlist."
            )
        enforced = True

    enforcement_decision = "APPROVED_AND_ENFORCED" if enforced else "APPROVED_NOT_ENFORCED"
    enforcement_label = "ACTIVE_DENYLIST_UPDATED" if enforced else "APPROVED_NOT_ENFORCED"

    if validated_ip:
        existing_block = await db.get(BlockedIPRecord, validated_ip)
        if existing_block:
            existing_block.reason = payload.action_type
            existing_block.action_id = payload.action_id
            existing_block.operator_id = operator_principal
            existing_block.expires_at = expires_at_dt
            existing_block.active = True
            existing_block.created_at = datetime.now(UTC)
        else:
            db.add(
                BlockedIPRecord(
                    ip=validated_ip,
                    reason=payload.action_type,
                    action_id=payload.action_id,
                    operator_id=operator_principal,
                    expires_at=expires_at_dt,
                    active=True,
                )
            )

        inc_stmt = select(IncidentRecord).where(
            IncidentRecord.source_ip == validated_ip,
            IncidentRecord.status == "ACTIVE",
        )
        inc_res = await db.execute(inc_stmt)
        for inc_record in inc_res.scalars().all():
            inc_record.status = "CONTAINED"

    entry = await record_audit_entry(
        session=db,
        action_type="COUNTERMEASURE_APPROVED",
        actor=f"HUMAN_OPERATOR ({operator_principal})",
        model_used="HUMAN_IN_THE_LOOP",
        verdict={
            "action_id": payload.action_id,
            "target": target,
            "action_type": payload.action_type,
            "decision": enforcement_decision,
            "enforcement_policy": "PERIMETER_FIREWALL_DROP" if enforced else "NO_LOCAL_LIMITER_ATTACHED",
            "expires_at": expires_at_dt.isoformat() if expires_at_dt else None,
        },
        human_approved=True,
        operator_id=operator_principal,
        commit=False,
    )
    await db.commit()
    await db.refresh(entry)

    try:
        await ws_manager.broadcast({
            "type": "denylist_updated",
            "ip": target,
            "action": "blocked" if enforced else "approved_not_enforced",
            "expires_at": expires_at_dt.isoformat() if expires_at_dt else None,
        })
    except Exception:
        pass

    return {
        "status": "APPROVED",
        "audit_id": str(entry.id),
        "timestamp": entry.ts.isoformat(),
        "action_id": payload.action_id,
        "target": target,
        "operator_id": operator_principal,
        "expires_at": expires_at_dt.isoformat() if expires_at_dt else None,
        "enforcement": enforcement_label,
        "message": (
            f"Countermeasure {payload.action_id} approved by {operator_principal}. IP {target} placed in active denylist."
            if enforced
            else f"Countermeasure {payload.action_id} logged by {operator_principal}, but not enforced in local limiter (non-IP target or limiter unavailable)."
        ),
    }


@router.get("/ratelimiter/denylist", summary="List currently blocked IPs")
async def list_denylist(_: str = Depends(verify_api_key)):
    """Retrieve active defensive IP denylist enforced by the perimeter guard."""
    denied = sorted(default_limiter.denylist) if default_limiter else []
    entries = default_limiter.get_denylist_entries() if default_limiter else []
    return {
        "active_denied_ips": denied,
        "count": len(denied),
        "entries": entries,
    }


@router.delete("/ratelimiter/denylist/{ip}", summary="Remove IP from defensive block list")
async def remove_denylist(
    ip: str,
    db: AsyncSession = Depends(get_db),
    operator_principal: str = Depends(verify_api_key),
):
    """Operator unblock action."""
    cleaned = ip.strip()
    if default_limiter:
        default_limiter.remove_from_denylist(cleaned)

    block_rec = await db.get(BlockedIPRecord, cleaned)
    if block_rec:
        block_rec.active = False

    await record_audit_entry(
        session=db,
        action_type="DENYLIST_UNBLOCKED",
        actor=f"HUMAN_OPERATOR ({operator_principal})",
        model_used="HUMAN_IN_THE_LOOP",
        verdict={"target": cleaned, "decision": "REMOVED_FROM_DENYLIST"},
        human_approved=True,
        operator_id=operator_principal,
        commit=False,
    )
    await db.commit()

    try:
        await ws_manager.broadcast({
            "type": "denylist_updated",
            "ip": cleaned,
            "action": "unblocked",
        })
    except Exception:
        pass

    return {"status": "removed", "ip": cleaned}



@router.get("/sovereignty/status", summary="Data Sovereignty & Local LLM Status")
async def sovereignty_status(_: str = Depends(verify_api_key)):
    """Report on-prem data sovereignty compliance."""
    provider_name = triage_agent.provider.provider_name if hasattr(triage_agent, "provider") else os.getenv("LLM_PROVIDER", "offline")
    return {
        "sovereignty_mode": "BANGLADESH_ON_PREM_ONLY" if SOVEREIGNTY_STATE["local_mode"] else "CLOUD_HYBRID",
        "cloud_egress_blocked": SOVEREIGNTY_STATE["cloud_egress_blocked"],
        "pii_redaction_enforced": SOVEREIGNTY_STATE["pii_redaction_enforced"],
        "active_llm_backend": provider_name,
        "lan_active_scan_enabled": is_lan_scan_enabled(),
        "compliance_notes": "Security telemetry never leaves local host in sovereignty mode."
    }


@router.post("/sovereignty/toggle", summary="Toggle Local Sovereignty vs Cloud Mode")
async def toggle_sovereignty(
    payload: ToggleSovereigntyRequest,
    db: AsyncSession = Depends(get_db),
    operator_principal: str = Depends(verify_api_key),
):
    """Toggle between offline/local mode (Ollama / offline RAG) and cloud LLM mode, persisted in DB."""
    mode = payload.mode.lower()
    new_state = set_sovereignty_mode(mode)
    refresh_all_providers()
    triage_agent.refresh_provider()
    analyst_assistant.refresh_provider()

    existing_setting = await db.get(SystemSettingRecord, "sovereignty_mode")
    if existing_setting:
        existing_setting.value = mode
        existing_setting.updated_at = datetime.now(UTC)
    else:
        db.add(SystemSettingRecord(key="sovereignty_mode", value=mode))
    await db.commit()

    if mode == "local":
        message = "Data sovereignty active: Cloud egress blocked. Using local engine."
    elif triage_agent.provider.provider_name == "deterministic-offline-rag":
        message = "Cloud egress permitted, but no cloud API keys configured; staying on deterministic-offline-rag."
    else:
        message = "Cloud mode enabled: External LLM APIs permitted."

    try:
        await record_audit_entry(
            session=db,
            action_type="SOVEREIGNTY_MODE_CHANGED",
            actor=f"SECURITY_OPERATOR ({operator_principal})",
            model_used=triage_agent.provider.provider_name,
            verdict={"mode": mode, "cloud_egress_blocked": new_state["cloud_egress_blocked"]},
            human_approved=True,
            operator_id=operator_principal,
        )
    except Exception:
        pass

    return {
        "current_mode": mode,
        "sovereignty_state": new_state,
        "active_llm_backend": triage_agent.provider.provider_name,
        "message": message
    }

