"""
SQLAlchemy ORM models for Prohori AI
Supports Postgres JSONB and SQLite JSON fallback seamlessly.
"""

import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import CHAR, JSON, TypeDecorator

from .database import Base


class GUID(TypeDecorator):
    """Platform-independent GUID type.
    Uses PostgreSQL's UUID type, otherwise uses CHAR(36).
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == "postgresql":
            return str(value)
        else:
            if not isinstance(value, uuid.UUID):
                return str(uuid.UUID(str(value)))
            else:
                return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(str(value))
            return value


class CompatibleJSON(TypeDecorator):
    """Platform-independent JSON type.
    Uses PostgreSQL's JSONB, otherwise uses JSON.
    """
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        else:
            return dialect.type_descriptor(JSON())


class EventRecord(Base):
    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid4)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC), index=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    details: Mapped[dict[str, Any]] = mapped_column(CompatibleJSON(), nullable=False, default=dict)
    analyst: Mapped[dict[str, Any] | None] = mapped_column(CompatibleJSON(), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "severity IN ('info', 'low', 'medium', 'high', 'critical')",
            name="ck_events_severity_valid",
        ),
        Index("ix_events_source_severity", "source", "severity"),
        Index("ix_events_ts_severity", "ts", "severity"),
    )


class IncidentRecord(Base):
    """Correlated attack campaigns with lifecycle states (ACTIVE, CONTAINED, RESOLVED)."""
    __tablename__ = "incidents"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid4)
    incident_id: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC), index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
    source_ip: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ACTIVE", index=True)
    event_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary_en: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    summary_bn: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    first_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    event_ids: Mapped[list[str]] = mapped_column(CompatibleJSON(), nullable=False, default=list)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(CompatibleJSON(), nullable=True, default=dict)

    __table_args__ = (
        CheckConstraint(
            "severity IN ('info', 'low', 'medium', 'high', 'critical')",
            name="ck_incidents_severity_valid",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'CONTAINED', 'RESOLVED')",
            name="ck_incidents_status_valid",
        ),
        Index("ix_incidents_ip_status", "source_ip", "status"),
        Index("ix_incidents_severity_status", "severity", "status"),
    )


class BlockedIPRecord(Base):
    """Persistent defensive denylist entries so operator blocks survive restarts."""
    __tablename__ = "blocked_ips"

    ip: Mapped[str] = mapped_column(String(100), primary_key=True, index=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="Operator HITL approval")
    action_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    operator_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)


class SystemSettingRecord(Base):
    """Persisted operator configuration state (e.g. sovereignty mode) across restarts."""
    __tablename__ = "system_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))



