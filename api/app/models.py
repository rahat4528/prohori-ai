"""
Shared Event Schema for Prohori AI
Single source of truth imported by all sensors, API endpoints, and agents.
"""

from __future__ import annotations

import ipaddress
import json
import re
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_DETAILS_JSON_BYTES = 65_536
MAX_DETAILS_DEPTH = 6
MAX_DETAILS_KEYS = 64
MAX_DETAIL_STR_LEN = 4096
MAX_CLIENT_TS_SKEW_SECONDS = 300


def _validate_json_structure(value: Any, depth: int = 0) -> None:
    if depth > MAX_DETAILS_DEPTH:
        raise ValueError(f"Event details exceed maximum nesting depth ({MAX_DETAILS_DEPTH}).")
    if isinstance(value, dict):
        if len(value) > MAX_DETAILS_KEYS:
            raise ValueError(f"Event details object exceeds maximum key count ({MAX_DETAILS_KEYS}).")
        for k, v in value.items():
            if len(str(k)) > 128:
                raise ValueError("Event details key name exceeds 128 characters.")
            _validate_json_structure(v, depth + 1)
    elif isinstance(value, list):
        if len(value) > 100:
            raise ValueError("Event details array exceeds maximum length (100).")
        for item in value:
            _validate_json_structure(item, depth + 1)
    elif isinstance(value, str):
        if len(value) > MAX_DETAIL_STR_LEN:
            raise ValueError(f"Event details string value exceeds {MAX_DETAIL_STR_LEN} characters.")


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
    """Payload accepted when creating/ingesting an event (forbids caller analyst overrides)."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True, extra="forbid")

    ts: datetime = Field(
        default_factory=lambda: datetime.now(UTC),
        description="Event timestamp in UTC (validated within +/-300s of server clock)",
    )
    source: EventSource = Field(..., description="Sensor or subsystem generating the event")
    severity: EventSeverity = Field(..., description="Initial severity assessment")
    type: str = Field(..., min_length=1, max_length=100, description="Specific event classification")
    details: dict[str, Any] = Field(default_factory=dict, description="Raw metadata and context payload (<= 64 KB)")

    @field_validator("ts", mode="after")
    @classmethod
    def ensure_utc_and_skew_bounded(cls, value: datetime) -> datetime:
        """Guarantee UTC tzinfo and reject stale/future backdated timestamps outside +/- 5 min."""
        utc_val = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        now = datetime.now(UTC)
        max_delta = timedelta(seconds=MAX_CLIENT_TS_SKEW_SECONDS)
        if abs(now - utc_val) > max_delta:
            raise ValueError(
                f"Client timestamp outside allowed +/-{MAX_CLIENT_TS_SKEW_SECONDS}s server clock window."
            )
        return utc_val

    @field_validator("type", mode="after")
    @classmethod
    def sanitize_type(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Event type cannot be empty or whitespace.")
        return cleaned

    @field_validator("details", mode="after")
    @classmethod
    def validate_details_limits(cls, value: dict[str, Any]) -> dict[str, Any]:
        _validate_json_structure(value)
        encoded = json.dumps(value, default=str).encode("utf-8")
        if len(encoded) > MAX_DETAILS_JSON_BYTES:
            raise ValueError(f"Event details payload exceeds {MAX_DETAILS_JSON_BYTES} bytes limit.")
        return value


class Event(BaseModel):
    """Full persisted event model returned by API with server-assigned identity and triage enrichment."""

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID = Field(default_factory=uuid4, description="Server-assigned UUID for this event")
    ts: datetime = Field(..., description="Event timestamp in UTC (ISO 8601)")
    source: EventSource = Field(..., description="Sensor or subsystem generating the event")
    severity: EventSeverity = Field(..., description="Reconciled severity assessment")
    type: str = Field(..., min_length=1, max_length=100, description="Specific event classification")
    details: dict[str, Any] = Field(default_factory=dict, description="Redacted metadata and context payload")
    analyst: dict[str, Any] | None = Field(
        default=None,
        description="Server-generated AI analyst triage enrichment, citations, and recommendations",
    )

    @field_validator("ts", mode="after")
    @classmethod
    def ensure_utc_ts(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class EventListResponse(BaseModel):
    """Paginated list of events."""
    total: int
    limit: int
    offset: int
    events: list[Event]


class DeviceRegisterRequest(BaseModel):
    """Client device registration request."""
    device_id: str = Field(..., min_length=1, max_length=120, description="Unique persistent client device identifier")
    device_name: str | None = Field(default=None, max_length=160, description="Human readable device name/platform")
    device_model: str | None = Field(default=None, max_length=120, description="Resolved hardware/phone model if known")
    user_agent: str | None = Field(default=None, max_length=512, description="Client User-Agent string")


_MAC_PATTERN = re.compile(r"^[0-9A-Fa-f]{2}(?:[:-][0-9A-Fa-f]{2}){5}$")


class DeviceLabelRequest(BaseModel):
    """Assign or clear a persistent operator nickname for a connected device."""

    model_config = ConfigDict(extra="forbid")

    mac_address: str = Field(default="", max_length=32, description="Normalized device MAC address (preferred key)")
    ip_address: str = Field(default="", max_length=64, description="Device IPv4/IPv6 address (fallback key)")
    label: str = Field(default="", max_length=80, description="Custom device nickname; empty clears custom label")

    @field_validator("label", mode="after")
    @classmethod
    def clean_label(cls, value: str) -> str:
        cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", value).strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned[:80]

    @field_validator("mac_address", mode="after")
    @classmethod
    def clean_mac(cls, value: str) -> str:
        raw = value.strip()
        if not raw or raw.upper() in ("HOST_INTERFACE", "REMOTE_BROWSER"):
            return ""
        if not _MAC_PATTERN.match(raw):
            raise ValueError("Invalid MAC address format.")
        norm = raw.replace(":", "-").upper()
        if norm in ("00-00-00-00-00-00", "FF-FF-FF-FF-FF-FF"):
            return ""
        return norm

    @field_validator("ip_address", mode="after")
    @classmethod
    def clean_ip(cls, value: str) -> str:
        raw = value.strip()
        if not raw:
            return ""
        ipaddress.ip_address(raw)
        return raw


class ConnectedDevice(BaseModel):
    """Model representing an active or recent client device connected to Prohori AI."""
    device_id: str
    device_name: str
    detected_name: str = ""
    custom_label: str = ""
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
    """Unified response listing connected sessions and discovered LAN endpoints."""
    devices: list[ConnectedDevice]
    total_connected_consoles: int
    total_lan_devices: int
    total_registered: int
    risk_summary: dict[str, int] = Field(default_factory=dict)
    local_ip: str = "127.0.0.1"
    default_gateway: str | None = None
    subnet: str = "192.168.1.0/24"
    timestamp: str
