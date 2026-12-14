"""
Hash-Chained Audit Trail for Prohori AI
Provides append-only storage with SHA-256 chain linking and integrity verification
for every AI reasoning verdict and Human-in-the-Loop operator countermeasure.
"""

import asyncio
import hashlib
import json
import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, Index, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .db_models import GUID, CompatibleJSON

logger = logging.getLogger("prohori.audit")
_AUDIT_CHAIN_LOCK = asyncio.Lock()
GENESIS_HASH = "0" * 64


class AuditRecordModel(Base):
    """Append-only, hash-chained database record of AI and Operator actions."""
    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(GUID(), primary_key=True, default=uuid4)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC), index=True)
    action_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(50), nullable=False, default="AI_ANALYST")
    input_event_id: Mapped[UUID | None] = mapped_column(GUID(), nullable=True, index=True)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    citations: Mapped[list[str] | None] = mapped_column(CompatibleJSON(), nullable=True)
    verdict: Mapped[dict[str, Any]] = mapped_column(CompatibleJSON(), nullable=False)
    human_approved: Mapped[bool] = mapped_column(Boolean(), nullable=False, default=False)
    operator_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    prev_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entry_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    __table_args__ = (
        Index("ix_audit_ts_action", "ts", "action_type"),
    )


class AuditEntryCreate(BaseModel):
    action_type: str
    actor: str = "AI_ANALYST"
    input_event_id: UUID | None = None
    model_used: str
    citations: list[str] = Field(default_factory=list)
    verdict: dict[str, Any]
    human_approved: bool = False
    operator_id: str | None = None


class AuditEntryResponse(BaseModel):
    id: UUID
    ts: datetime
    action_type: str
    actor: str
    input_event_id: UUID | None = None
    model_used: str
    citations: list[str] | None = None
    verdict: dict[str, Any]
    human_approved: bool
    operator_id: str | None = None
    prev_hash: str | None = None
    entry_hash: str | None = None


def compute_audit_entry_hash(
    prev_hash: str,
    *,
    entry_id: str,
    ts_iso: str,
    action_type: str,
    actor: str,
    input_event_id: str | None,
    model_used: str,
    citations: list[str],
    verdict: dict[str, Any],
    human_approved: bool,
    operator_id: str | None,
) -> str:
    """Compute canonical SHA-256 link digest over entry fields and previous hash."""
    canonical = json.dumps(
        {
            "prev_hash": prev_hash,
            "id": entry_id,
            "ts": ts_iso,
            "action_type": action_type,
            "actor": actor,
            "input_event_id": input_event_id,
            "model_used": model_used,
            "citations": citations,
            "verdict": verdict,
            "human_approved": bool(human_approved),
            "operator_id": operator_id,
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def record_audit_entry(
    session: AsyncSession,
    action_type: str,
    actor: str,
    model_used: str,
    verdict: dict[str, Any],
    input_event_id: UUID | None = None,
    citations: list[str] | None = None,
    human_approved: bool = False,
    operator_id: str | None = None,
    commit: bool = True,
) -> AuditRecordModel:
    """Append a hash-chained entry to the audit log."""
    async with _AUDIT_CHAIN_LOCK:
        prev_stmt = (
            select(AuditRecordModel.entry_hash)
            .where(AuditRecordModel.entry_hash.is_not(None))
            .order_by(AuditRecordModel.ts.desc())
            .limit(1)
        )
        prev_hash = (await session.execute(prev_stmt)).scalar_one_or_none() or GENESIS_HASH

        entry_id = uuid4()
        ts_now = datetime.now(UTC)
        clean_citations = citations or []
        entry_hash = compute_audit_entry_hash(
            prev_hash,
            entry_id=str(entry_id),
            ts_iso=ts_now.isoformat(),
            action_type=action_type,
            actor=actor,
            input_event_id=str(input_event_id) if input_event_id else None,
            model_used=model_used,
            citations=clean_citations,
            verdict=verdict,
            human_approved=human_approved,
            operator_id=operator_id,
        )

        entry = AuditRecordModel(
            id=entry_id,
            ts=ts_now,
            action_type=action_type,
            actor=actor,
            input_event_id=input_event_id,
            model_used=model_used,
            citations=clean_citations,
            verdict=verdict,
            human_approved=human_approved,
            operator_id=operator_id,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
        )
        session.add(entry)
        if commit:
            await session.commit()
            await session.refresh(entry)
        else:
            await session.flush()
        logger.info(f"AUDIT LOGGED: [{action_type}] by {actor} (Model: {model_used})")
        return entry


async def verify_audit_chain(session: AsyncSession) -> dict[str, Any]:
    """Verify hash-chain continuity and field digests across ordered audit entries."""
    rows = (
        await session.execute(select(AuditRecordModel).order_by(AuditRecordModel.ts.asc()))
    ).scalars().all()

    checked = 0
    expected_prev = GENESIS_HASH
    for row in rows:
        if not row.entry_hash:
            continue
        ts_dt = row.ts.replace(tzinfo=UTC) if row.ts.tzinfo is None else row.ts.astimezone(UTC)
        recomputed = compute_audit_entry_hash(
            row.prev_hash or GENESIS_HASH,
            entry_id=str(row.id),
            ts_iso=ts_dt.isoformat(),
            action_type=row.action_type,
            actor=row.actor,
            input_event_id=str(row.input_event_id) if row.input_event_id else None,
            model_used=row.model_used,
            citations=row.citations or [],
            verdict=row.verdict or {},
            human_approved=row.human_approved,
            operator_id=row.operator_id,
        )
        if row.prev_hash != expected_prev or row.entry_hash != recomputed:
            return {
                "valid": False,
                "checked_entries": checked,
                "total_entries": len(rows),
                "broken_entry_id": str(row.id),
            }
        expected_prev = row.entry_hash
        checked += 1

    return {
        "valid": True,
        "checked_entries": checked,
        "total_entries": len(rows),
        "head_hash": expected_prev if checked > 0 else GENESIS_HASH,
    }
