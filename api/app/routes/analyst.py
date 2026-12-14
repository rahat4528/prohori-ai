"""
FastAPI Routes for AI SOC Analyst
Exposes autonomous triage, 'Ask the Analyst', and incident correlation.
"""

import asyncio
import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from analyst.agents.advisor import response_advisor
from analyst.agents.correlation import correlation_agent
from analyst.agents.triage import triage_agent
from analyst.ask import analyst_assistant
from knowledge.retriever import kb_retriever
from sensors.ip_utils import extract_client_ip
from sensors.ratelimiter.limiter import SlidingWindowRateLimiter

from ..audit import record_audit_entry
from ..auth import verify_api_key
from ..connection_mgr import ws_manager
from ..database import get_db
from ..db_models import EventRecord, IncidentRecord
from ..models import Event, EventSeverity, EventSource

router = APIRouter(prefix="/analyst", tags=["AI SOC Analyst"])

_ask_limiter = SlidingWindowRateLimiter(
    window_seconds=30,
    max_requests=15,
    temp_block_seconds=30,
    extended_block_seconds=120,
)


class AskRequest(BaseModel):
    query: str | None = Field(None, max_length=500, description="Free-text operator question")
    question: str | None = Field(None, max_length=500, description="Alternative field for operator question")
    language: str | None = Field(None, pattern="^(en|bn)$", description="'en' for English, 'bn' for Bangla")
    event_context: dict[str, Any] | None = Field(None, description="Context of the currently selected security event")

    @field_validator("event_context", mode="after")
    @classmethod
    def limit_event_context_size(cls, value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is None:
            return None
        if len(json.dumps(value, default=str).encode("utf-8")) > 16_384:
            raise ValueError("event_context exceeds 16 KB limit.")
        return value

    @model_validator(mode="after")
    def validate_query_or_question(self):
        raw_text = self.query or self.question
        if not raw_text or not raw_text.strip():
            raise ValueError("A non-empty 'query' or 'question' must be provided.")
        self.query = raw_text.strip()
        self.question = raw_text.strip()
        return self


def _enforce_ask_rate_limit(request: Request) -> None:
    client_ip = extract_client_ip(request, default_host="127.0.0.1")
    decision = _ask_limiter.evaluate(client_ip, str(request.url.path))
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Ask Analyst rate limit exceeded. Retry in {decision.retry_after}s.",
            headers={"Retry-After": str(decision.retry_after)},
        )


class AskResponse(BaseModel):
    question: str
    answer: str
    language: str
    citations: list[str]
    referenced_event_ids: list[str]
    provider: str
    model: str = "deterministic-rules-stix2.1"


class IncidentStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(ACTIVE|CONTAINED|RESOLVED)$", description="New incident status")
    operator_id: str = Field(default="SECURITY_OPERATOR", min_length=1, max_length=100, description="Identity of operator making update")
    notes: str | None = Field(None, description="Operational notes regarding status change")



@router.post("/triage/{event_id}", response_model=Event, summary="Trigger autonomous AI triage on an event")
async def trigger_triage(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_api_key),
):
    """Analyze a specific event using RAG grounding over MITRE ATT&CK & CVEs.

    Writes bilingual incident narrative and recommendations back to the event.
    """
    stmt = select(EventRecord).where(EventRecord.id == event_id)
    result = await db.execute(stmt)
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with id '{event_id}' not found"
        )

    event_dict: dict[str, Any] = {
        "id": str(record.id),
        "ts": record.ts.isoformat() if record.ts else "",
        "source": record.source,
        "severity": record.severity,
        "type": record.type,
        "details": record.details or {},
        "analyst": record.analyst
    }

    # Execute autonomous triage
    triage_result = await triage_agent.triage_event(event_dict)

    # Attach response recommendations
    recommendations = response_advisor.recommend_actions(event_dict)
    triage_result["recommendations"] = recommendations

    # Persist enrichment back into event record
    record.analyst = triage_result
    # Reconcile severity if analyst upgraded it
    if triage_result.get("severity"):
        record.severity = triage_result["severity"]

    await db.commit()
    await db.refresh(record)

    event_out = Event(
        id=record.id,
        ts=record.ts,
        source=EventSource(record.source),
        severity=EventSeverity(record.severity),
        type=record.type,
        details=record.details or {},
        analyst=record.analyst
    )

    # Broadcast updated enrichment to active WebSocket consoles
    await ws_manager.broadcast({
        "type": "event_enriched",
        "event": event_out.model_dump(mode="json")
    })

    return event_out


@router.post("/ask", response_model=AskResponse, summary="Ask the AI SOC Analyst a natural-language question")
async def ask_analyst(
    payload: AskRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Answer natural language security questions grounded in recent telemetry and MITRE ATT&CK.

    Supports English and Bangla. Requires authentication and enforces per-IP rate limiting.
    """
    _enforce_ask_rate_limit(request)
    # Fetch 10 most recent events for context
    stmt = select(EventRecord).order_by(desc(EventRecord.ts)).limit(10)
    result = await db.execute(stmt)
    records = result.scalars().all()

    recent_events: list[dict[str, Any]] = [
        {
            "id": str(r.id),
            "ts": r.ts.isoformat() if r.ts else "",
            "source": r.source,
            "severity": r.severity,
            "type": r.type,
            "details": r.details or {}
        }
        for r in records
    ]

    answer_dict = await analyst_assistant.answer_question(
        question=payload.query or "",
        recent_events=recent_events,
        language_override=payload.language,
        event_context=payload.event_context
    )

    return AskResponse(**answer_dict)


@router.post("/ask/stream", summary="Stream natural-language response from AI SOC Analyst via SSE")
async def ask_analyst_stream(
    payload: AskRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Answer natural language security questions with Server-Sent Events (SSE) streaming."""
    _enforce_ask_rate_limit(request)
    stmt = select(EventRecord).order_by(desc(EventRecord.ts)).limit(10)
    result = await db.execute(stmt)
    records = result.scalars().all()

    recent_events: list[dict[str, Any]] = [
        {
            "id": str(r.id),
            "ts": r.ts.isoformat() if r.ts else "",
            "source": r.source,
            "severity": r.severity,
            "type": r.type,
            "details": r.details or {}
        }
        for r in records
    ]

    answer_dict = await analyst_assistant.answer_question(
        question=payload.query or "",
        recent_events=recent_events,
        language_override=payload.language,
        event_context=payload.event_context
    )

    full_answer = answer_dict.get("answer", "")
    citations = answer_dict.get("citations", [])
    ref_events = answer_dict.get("referenced_event_ids", [])
    provider = answer_dict.get("provider", "offline")
    lang = answer_dict.get("language", "en")

    async def event_generator():
        tokens = full_answer.split(" ")
        for i, token in enumerate(tokens):
            chunk = token + (" " if i < len(tokens) - 1 else "")
            payload_data = {"chunk": chunk, "done": False}
            yield f"data: {json.dumps(payload_data)}\n\n"
            await asyncio.sleep(0.015)

        final_data = {
            "chunk": "",
            "done": True,
            "question": payload.query,
            "answer": full_answer,
            "citations": citations,
            "referenced_event_ids": ref_events,
            "provider": provider,
            "language": lang
        }
        yield f"data: {json.dumps(final_data)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/knowledge/{doc_id}", summary="Retrieve full MITRE ATT&CK technique or CVE document")
async def get_knowledge_doc(
    doc_id: str,
    _: str = Depends(verify_api_key),
):
    """Retrieve full grounding document by technique or vulnerability ID (e.g., T1110.001, CVE-2023-38606)."""
    doc = kb_retriever.get_document_by_id(doc_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Knowledge document '{doc_id}' not found"
        )
    return doc


def _parse_iso_dt(val: str | None) -> datetime | None:
    if not val:
        return None
    try:
        dt = datetime.fromisoformat(val)
        return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    except ValueError:
        return None


@router.get("/incidents", summary="Get correlated multi-stage attack incidents")
async def list_incidents(
    limit: int = Query(100, ge=10, le=500),
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Correlate recent events into attack campaign chains with persistent lifecycle status."""
    stmt = select(EventRecord).order_by(desc(EventRecord.ts)).limit(limit)
    result = await db.execute(stmt)
    records = result.scalars().all()

    events: list[dict[str, Any]] = [
        {
            "id": str(r.id),
            "ts": r.ts.isoformat() if r.ts else "",
            "source": r.source,
            "severity": r.severity,
            "type": r.type,
            "details": r.details or {},
            "analyst": r.analyst
        }
        for r in records
    ]

    correlated = correlation_agent.correlate_events(events)

    output_incidents = []
    for inc_data in correlated:
        inc_id = inc_data["incident_id"]
        ip = inc_data["source_ip"]
        first_dt = _parse_iso_dt(inc_data.get("first_seen"))
        last_dt = _parse_iso_dt(inc_data.get("last_seen"))
        ev_ids = [str(e.get("id")) for e in inc_data.get("events", [])]

        rec_stmt = select(IncidentRecord).where(IncidentRecord.incident_id == inc_id)
        rec_result = await db.execute(rec_stmt)
        record = rec_result.scalars().first()

        if not record and ip:
            rec_stmt_ip = (
                select(IncidentRecord)
                .where(IncidentRecord.source_ip == ip)
                .order_by(IncidentRecord.created_at.desc())
            )
            rec_result_ip = await db.execute(rec_stmt_ip)
            record = rec_result_ip.scalars().first()

        if not record:
            record = IncidentRecord(
                incident_id=inc_id,
                source_ip=ip,
                severity=inc_data["severity"],
                status="ACTIVE",
                event_count=inc_data["event_count"],
                summary_en=inc_data["summary_en"],
                summary_bn=inc_data["summary_bn"],
                first_seen=first_dt,
                last_seen=last_dt,
                event_ids=ev_ids,
            )
            db.add(record)
            try:
                await db.commit()
                await db.refresh(record)
            except IntegrityError:
                await db.rollback()
                rec_result = await db.execute(select(IncidentRecord).where(IncidentRecord.incident_id == inc_id))
                record = rec_result.scalars().first()
                if record is None:
                    continue
        else:
            record.event_count = inc_data["event_count"]
            record.severity = inc_data["severity"]
            record.summary_en = inc_data["summary_en"]
            record.summary_bn = inc_data["summary_bn"]
            record.first_seen = first_dt or record.first_seen
            record.last_seen = last_dt or record.last_seen
            record.event_ids = ev_ids
            await db.commit()
            await db.refresh(record)

        inc_dict = dict(inc_data)
        inc_dict["incident_id"] = record.incident_id
        inc_dict["status"] = record.status
        output_incidents.append(inc_dict)

    return {
        "total_incidents": len(output_incidents),
        "incidents": output_incidents
    }


@router.patch("/incidents/{incident_id}/status", summary="Update incident lifecycle status (ACTIVE, CONTAINED, RESOLVED)")
async def update_incident_status(
    incident_id: str,
    payload: IncidentStatusUpdate,
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_api_key),
):
    """Update incident containment/resolution status and log to audit trail."""
    stmt = select(IncidentRecord).where(IncidentRecord.incident_id == incident_id)
    result = await db.execute(stmt)
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found"
        )

    old_status = record.status
    record.status = payload.status
    await db.commit()
    await db.refresh(record)

    # Log to immutable audit record
    await record_audit_entry(
        session=db,
        action_type="INCIDENT_STATUS_CHANGE",
        actor=payload.operator_id,
        model_used="HUMAN_OPERATOR",
        citations=[],
        verdict={
            "incident_id": incident_id,
            "old_status": old_status,
            "new_status": payload.status,
            "source_ip": record.source_ip,
            "notes": payload.notes or "Status updated via SOC console"
        },
        human_approved=True,
        operator_id=payload.operator_id,
        commit=False,
    )
    await db.commit()

    # Broadcast status change to consoles
    await ws_manager.broadcast({
        "type": "incident_status_changed",
        "incident_id": record.incident_id,
        "status": record.status,
        "operator_id": payload.operator_id
    })

    return {
        "incident_id": record.incident_id,
        "status": record.status,
        "source_ip": record.source_ip,
        "updated_at": record.updated_at.isoformat() if record.updated_at else ""
    }


