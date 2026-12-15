"""
FastAPI Routes for Data Sovereignty, Local LLM Mode, and Immutable Audit Log
"""

import ipaddress
import os
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Literal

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
from ..db_models import BlockedIPRecord, IncidentRecord, SystemSettingRecord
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
    _: None = Depends(verify_api_key),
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
        actor="HUMAN_OPERATOR",
        model_used="HUMAN_IN_THE_LOOP",
        verdict={"target": cleaned, "decision": "REMOVED_FROM_DENYLIST"},
        human_approved=True,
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

