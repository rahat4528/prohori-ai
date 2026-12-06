"""
Shared Event Schema for Prohori AI
Single source of truth imported by all sensors, API endpoints, and agents.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventSource(str, Enum):
    SCANNER = "scanner"
    HONEYPOT = "honeypot"
    RATELIMITER = "ratelimiter"
    ANALYST = "analyst"


class EventSeverity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EventCreate(BaseModel):
    """Payload accepted when creating/ingesting an event."""
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID = Field(default_factory=uuid4, description="Unique UUID for this event")
    ts: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Event timestamp in UTC (ISO 8601)"
    )

    @field_validator("ts", mode="after")
    @classmethod
    def ensure_utc_ts(cls, value: datetime) -> datetime:
        """Guarantee UTC tzinfo when reading naive timestamps from SQLite."""
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
    source: EventSource = Field(..., description="Sensor or subsystem generating the event")
    severity: EventSeverity = Field(..., description="Initial severity assessment")
    type: str = Field(..., min_length=1, max_length=100, description="Specific event classification")
    details: dict[str, Any] = Field(default_factory=dict, description="Raw metadata and context payload (JSONB)")
    analyst: dict[str, Any] | None = Field(
        default=None,
        description="Analyst enrichment, triage summary, citations, or recommendations (JSONB)"
    )


class Event(EventCreate):
    """Full persisted event model with identity and timestamp guaranteed."""


class EventFilter(BaseModel):
    """Query filters for event listing."""
    source: EventSource | None = None
    severity: EventSeverity | None = None
    type: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


class EventListResponse(BaseModel):
    """Paginated list of events."""
    total: int
    limit: int
    offset: int
    events: list[Event]


class DeviceRegisterRequest(BaseModel):
    """Client device registration request."""
    device_id: str = Field(..., description="Unique persistent client device identifier")
    device_name: str | None = Field(default=None, description="Human readable device name/platform")
    user_agent: str | None = Field(default=None, description="Client User-Agent string")


class ConnectedDevice(BaseModel):
    """Model representing an active or recent client device connected to Prohori AI."""
    device_id: str
    device_name: str
    ip_address: str
    mac_address: str = ""
    mac_vendor: str = ""
    device_type: str = "unknown"  # server, router, laptop, mobile, iot, unknown
    discovery_source: str = "lan_arp_scan"  # websocket_session, lan_arp_scan, both
    user_agent: str = ""
    status: str = Field(default="detected", description="online, reachable, detected, or offline")
    is_local_host: bool = False
    is_gateway: bool = False
    has_active_console: bool = False
    connected_at: str = ""
    last_seen: str = ""
    risk_score: int = 0
    risk_level: str = "low"  # critical, high, medium, low
    exposure_role: str = "monitored_low_risk"  # vulnerable, active_target, suspicious_source, monitored_low_risk
    is_vulnerable: bool = False
    is_attack_target: bool = False
    is_blocked: bool = False
    correlated_alerts_count: int = 0
    active_incident_id: str | None = None
    open_ports: list[dict[str, Any]] = Field(default_factory=list)
    vulnerabilities: list[dict[str, Any]] = Field(default_factory=list)
    risk_reasons_en: list[str] = Field(default_factory=list)
    risk_reasons_bn: list[str] = Field(default_factory=list)
    target_likelihood_en: str = ""
    target_likelihood_bn: str = ""
    remediation_en: str = ""
    remediation_bn: str = ""


class ConnectedDeviceListResponse(BaseModel):
    """List of connected client devices and discovered LAN endpoints."""
    devices: list[ConnectedDevice]
    total_connected_consoles: int
    total_lan_devices: int
    total_registered: int
    risk_summary: dict[str, int] = Field(default_factory=dict)
    local_ip: str
    default_gateway: str | None = None
    subnet: str
    timestamp: str


