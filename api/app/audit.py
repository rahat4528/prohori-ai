"""
Prohori AI - Append-Only Immutable Security Audit Log
Records every AI Analyst reasoning step, RAG retrieval citation, and Human-in-the-Loop decision.
Essential for regulatory compliance, data sovereignty, and responsible AI auditability.
"""

import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, Index, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base
from .db_models import GUID, CompatibleJSON

logger = logging.getLogger("prohori.audit")


class AuditRecordModel(Base):
    """Immutable, append-only database record of AI and Operator actions."""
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
    """Append a new verified entry to the audit log."""
    entry = AuditRecordModel(
        id=uuid4(),
        ts=datetime.now(UTC),
        action_type=action_type,
        actor=actor,
        input_event_id=input_event_id,
        model_used=model_used,
        citations=citations or [],
        verdict=verdict,
        human_approved=human_approved,
        operator_id=operator_id
    )
    session.add(entry)
    if commit:
        await session.commit()
        await session.refresh(entry)
    else:
        await session.flush()
    logger.info(f"AUDIT LOGGED: [{action_type}] by {actor} (Model: {model_used})")
    return entry

