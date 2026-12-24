"""
Prohori AI - Event Ingestion & Streaming API
Defensive Security Operations Center Event Bus
"""

import asyncio
import hashlib
import json
import logging
import os
import sys
import time
import weakref
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from fastapi import (
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

# Ensure project root is available for sensor imports
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from analyst.agents.advisor import response_advisor
from analyst.agents.triage import TriageAgent, triage_agent
from analyst.providers import refresh_all_providers, set_sovereignty_mode
from analyst.providers.offline import DeterministicOfflineProvider
from analyst.redaction import redact_data, redact_string
from sensors.ip_utils import extract_client_ip, is_trusted_https_request

from . import database
from .audit import record_audit_entry
from .auth import (
    ensure_auth_configured,
    get_configured_api_key,
    is_authenticated_request,
    is_demo_mode,
    verify_api_key,
    verify_ws_api_key,
)
from .config import settings
from .connection_mgr import normalize_device_label_key, ws_manager
from .database import check_db_health, get_db, init_db
from .db_models import BlockedIPRecord, EventRecord, IncidentRecord, SystemSettingRecord
from .models import (
    ConnectedDeviceListResponse,
    DeviceLabelRequest,
    DeviceRegisterRequest,
    Event,
    EventCreate,
    EventListResponse,
    EventSeverity,
    EventSource,
)
from .network_discovery import is_lan_scan_enabled
from .routes.analyst import (
    correlate_and_persist_incidents,
    normalize_severity,
    safe_event_from_record,
)
from .routes.analyst import (
    router as analyst_router,
)
from .routes.auth import router as auth_router
from .routes.docs import router as docs_router
from .routes.sovereignty import router as sovereignty_router

try:
    from sensors.ratelimiter.limiter import default_limiter
    from sensors.ratelimiter.middleware import RateLimitMiddleware
    HAS_RATE_LIMITER = True
except ImportError:
    HAS_RATE_LIMITER = False



logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("prohori.api")

_background_tasks: set[asyncio.Task[Any]] = set()
# Dedup index: fingerprint -> (event_uuid, last_seen_monotonic)
_recent_fingerprints: dict[str, tuple[UUID, float]] = {}
# Optional explicit Idempotency-Key cache: key -> (event_uuid, payload_fingerprint, created_monotonic)
_recent_idempotency_keys: dict[str, tuple[UUID, str, float]] = {}
_FP_LOCKS_BY_LOOP: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, list[asyncio.Lock]] = (
    weakref.WeakKeyDictionary()
)


def _get_fp_lock(fingerprint: str) -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    shards = _FP_LOCKS_BY_LOOP.get(loop)
    if shards is None:
        shards = [asyncio.Lock() for _ in range(64)]
        _FP_LOCKS_BY_LOOP[loop] = shards
    return shards[int(fingerprint, 16) % len(shards)]
# Fast-path skip of DB correlation query when a non-urgent IP is seen once on current engine
_SEEN_CORRELATION_IPS: set[tuple[int, str]] = set()


def _track_task(task: asyncio.Task[Any]) -> asyncio.Task[Any]:
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return task


def _compute_event_fingerprint(source: str, event_type: str, details: dict[str, Any]) -> str:
    """Compute a deterministic fingerprint distinguishing distinct detail payloads while collapsing identical bursts."""
    volatile_keys = {
        "ts",
        "timestamp",
        "last_seen",
        "occurrence_count",
        "attempts_in_window",
        "fingerprint",
        "window_seconds",
        "deduplicated",
    }
    if event_type == "blocked_request":
        volatile_keys.update({"count", "retry_after", "window"})
    distinguishing = {
        k: v for k, v in details.items() if k not in volatile_keys
    }
    raw = json.dumps(
        {"source": source, "type": event_type, "details": distinguishing},
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


async def _restore_persisted_sovereignty() -> None:
    """Restore persisted local/cloud sovereignty setting from DB across server restarts."""
    try:
        async with database.AsyncSessionLocal() as session:
            setting = await session.get(SystemSettingRecord, "sovereignty_mode")
            if setting and setting.value in ("local", "cloud"):
                set_sovereignty_mode(setting.value)
                refresh_all_providers()
                logger.info(f"Restored persisted sovereignty mode: {setting.value}")
    except Exception as e:
        logger.debug(f"Could not restore persisted sovereignty mode: {e}")


async def _restore_persisted_denylist() -> None:
    """Load non-expired operator-approved IP blocks from DB into active limiter."""
    if not HAS_RATE_LIMITER:
        return
    try:
        now = datetime.now(UTC)
        async with database.AsyncSessionLocal() as session:
            stmt = select(BlockedIPRecord).where(BlockedIPRecord.active.is_(True))
            res = await session.execute(stmt)
            rows = res.scalars().all()
            restored = 0
            for row in rows:
                exp = row.expires_at
                if exp is not None and exp.tzinfo is None:
                    exp = exp.replace(tzinfo=UTC)
                if exp is not None and exp <= now:
                    row.active = False
                    continue
                exp_ts = exp.timestamp() if exp is not None else None
                if default_limiter.add_to_denylist(row.ip, expires_at=exp_ts):
                    restored += 1
            await session.commit()
            if restored:
                logger.info(f"Restored {restored} persisted denylist block(s) from database.")
    except Exception as e:
        logger.debug(f"Could not restore persisted denylist blocks: {e}")


async def _prune_excess_events() -> None:
    """Enforce bounded event retention without slowing down ingest requests."""
    max_events = settings.EVENT_RETENTION_MAX
    if max_events <= 0:
        return
    try:
        async with database.AsyncSessionLocal() as session:
            total = (await session.execute(select(func.count(EventRecord.id)))).scalar_one()
            excess = total - max_events
            if excess > 0:
                oldest_ids: list[UUID] = list(
                    (
                        await session.execute(
                            select(EventRecord.id).order_by(EventRecord.ts.asc()).limit(excess)
                        )
                    ).scalars().all()
                )
                if oldest_ids:
                    await session.execute(delete(EventRecord).where(EventRecord.id.in_(oldest_ids)))
                    await session.commit()
                    logger.info(f"Pruned {len(oldest_ids)} oldest event(s) to enforce retention cap ({max_events}).")
    except Exception as e:
        logger.debug(f"Event retention prune skipped: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager to enforce fail-closed auth, initialize DB, and restore defenses."""
    logger.info("Initializing Prohori Event API...")
    ensure_auth_configured("Event API")
    configured_key = get_configured_api_key()
    if not configured_key and is_demo_mode():
        logger.warning("=" * 72)
        logger.warning("EXPLICIT DEMO_MODE=true ACTIVE WITHOUT PROHORI_API_KEY.")
        logger.warning(
            "Telemetry and control routes allow unauthenticated local demo access. "
            "Do not expose DEMO_MODE=true on untrusted networks."
        )
        logger.warning("=" * 72)
    elif configured_key:
        logger.info("Fail-closed authentication active via X-API-Key and signed HttpOnly session cookie.")
    try:
        await init_db()
        await _restore_persisted_sovereignty()
        await _restore_persisted_denylist()
    except Exception as e:
        logger.warning(f"Initial DB connection could not be established: {e}. Will retry on requests.")

    async def background_lan_monitor():
        try:
            await asyncio.sleep(1)
            async with database.AsyncSessionLocal() as session:
                await _refresh_device_security_intel(session)
            await ws_manager.scan_and_refresh_lan(
                broadcast_after=False,
                active_port_scan=is_lan_scan_enabled(),
            )
        except Exception as e:
            logger.debug(f"Initial LAN discovery scan error: {e}")

        cycle = 0
        while True:
            try:
                await asyncio.sleep(25)
                async with database.AsyncSessionLocal() as session:
                    await _refresh_device_security_intel(session)
                await ws_manager.scan_and_refresh_lan(
                    broadcast_after=True,
                    active_port_scan=is_lan_scan_enabled(),
                )
                cycle += 1
                if cycle % 10 == 0:
                    await _prune_excess_events()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"Periodic LAN scan error: {e}")

    scan_task = asyncio.create_task(background_lan_monitor())
    yield
    scan_task.cancel()
    pending = [scan_task, *list(_background_tasks)]
    for t in pending:
        t.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    logger.info("Shutting down Prohori Event API...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Defensive AI-native Security Operations Center Event Bus",
    lifespan=lifespan
)

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Enforce standard defensive HTTP security headers on all responses."""
    _DOC_PATHS = (
        "/docs",
        "/redoc",
        "/pitchdeck",
        "/presentation",
        "/architecture",
        "/data",
        "/security",
    )

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Accept-CH"] = "Sec-CH-UA-Model, Sec-CH-UA-Platform, Sec-CH-UA-Platform-Version"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        path = request.url.path
        if any(path.startswith(p) for p in self._DOC_PATHS):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data:; "
                "frame-ancestors 'none'; base-uri 'self'"
            )
        else:
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
            )
        if is_trusted_https_request(request):
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

app.add_middleware(SecurityHeadersMiddleware)


MAX_API_BODY_BYTES = int(os.getenv("MAX_API_BODY_BYTES", str(1024 * 1024)))


class _BodyTooLargeError(Exception):
    pass


class ASGIBodySizeLimitMiddleware:
    """Reject oversized HTTP request bodies with HTTP 413 before parsing multi-MB JSON payloads."""

    def __init__(self, app_inner: Any, max_bytes: int = MAX_API_BODY_BYTES):
        self.app = app_inner
        self.max_bytes = max_bytes

    def _too_large_response(self) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            content={
                "error": "payload_too_large",
                "message": f"Request body exceeds {self.max_bytes} byte limit.",
            },
        )

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        for key, val in scope.get("headers", []):
            if key.lower() == b"content-length":
                try:
                    if int(val.decode("ascii")) > self.max_bytes:
                        resp = self._too_large_response()
                        await resp(scope, receive, send)
                        return
                except ValueError:
                    pass

        received = 0
        response_started = False
        body_too_large = False

        async def _guarded_receive():
            nonlocal received, body_too_large
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    body_too_large = True
                    raise _BodyTooLargeError()
            return message

        async def _guarded_send(message: Any) -> None:
            nonlocal response_started
            if body_too_large:
                return
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, _guarded_receive, _guarded_send)
        except _BodyTooLargeError:
            body_too_large = True

        if body_too_large and not response_started:
            resp = self._too_large_response()
            await resp(scope, receive, send)


app.add_middleware(ASGIBodySizeLimitMiddleware, max_bytes=MAX_API_BODY_BYTES)

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Safe global exception handler preventing information leakage (stack traces/internal paths)."""
    if isinstance(exc, _BodyTooLargeError):
        raise exc
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers
        )
    logger.error(f"Unhandled server error on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status": "error",
            "message": "An internal server error occurred. Security operations has been alerted.",
            "code": "INTERNAL_SERVER_ERROR"
        }
    )

# CORS configuration (strictly pinned to configured CORS_ORIGINS; LAN regex only if explicitly enabled)
_allow_creds = "*" not in settings.CORS_ORIGINS
_allow_lan_cors = os.getenv("ALLOW_LAN_CORS", "false").strip().lower() in ("1", "true", "yes")
_local_lan_origin_regex = (
    r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|"
    r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?$"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=_local_lan_origin_regex if _allow_lan_cors else None,
    allow_credentials=_allow_creds,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def on_rate_limit_block(event_data: dict):
    """Direct persistence, triage, and broadcast when RateLimitMiddleware triggers on API."""
    try:
        scrubbed_details = redact_data(event_data.get("details") or {})
        fp = _compute_event_fingerprint(
            event_data["source"], event_data["type"], scrubbed_details
        )
        scrubbed_details["fingerprint"] = fp
        scrubbed_details.setdefault("occurrence_count", 1)

        raw_event = {
            "source": event_data["source"],
            "severity": event_data["severity"],
            "type": event_data["type"],
            "details": scrubbed_details,
        }
        try:
            triage_res = await deterministic_triage_agent.triage_event(raw_event)
            triage_res["recommendations"] = response_advisor.recommend_actions(raw_event)
            sev_val = normalize_severity(
                triage_res.get("severity") or event_data["severity"],
                fallback=str(event_data.get("severity", "medium")),
            )
        except Exception:
            triage_res = None
            sev_val = normalize_severity(event_data.get("severity"), fallback="medium")

        async with database.AsyncSessionLocal() as session:
            record = EventRecord(
                source=event_data["source"],
                severity=sev_val,
                type=event_data["type"],
                details=scrubbed_details,
                analyst=triage_res,
            )
            session.add(record)
            await session.flush()
            if triage_res:
                await record_audit_entry(
                    session=session,
                    action_type="AI_TRIAGE_PERFORMED",
                    actor="AI_SOC_ANALYST",
                    model_used=triage_res.get("provider", "deterministic-offline-rag"),
                    verdict={
                        "summary_en": triage_res.get("narrative_en"),
                        "severity": sev_val,
                        "mitre": triage_res.get("mitre_technique"),
                    },
                    input_event_id=record.id,
                    citations=triage_res.get("citations", []),
                    human_approved=False,
                    commit=True,
                )
            else:
                await session.commit()
            await session.refresh(record)

            event_out = safe_event_from_record(record)
            target_ip = str(scrubbed_details.get("source_ip") or scrubbed_details.get("target_host") or "internal_lab")
            try:
                await correlate_and_persist_incidents(session, target_ip=target_ip)
            except Exception as corr_err:
                logger.warning(f"Incident correlation failed on rate-limit event: {corr_err}")
            await ws_manager.broadcast({
                "type": "new_event",
                "event": event_out.model_dump(mode="json")
            })
            logger.info(f"API RateLimiter blocked request from {scrubbed_details.get('source_ip')} and broadcasted event.")
    except Exception as e:
        logger.warning(f"Error persisting rate limit event: {e}")


# Attach API Abuse Guard middleware if available
if HAS_RATE_LIMITER:
    app.add_middleware(
        RateLimitMiddleware,
        limiter=default_limiter,
        event_api_url="http://127.0.0.1:8000",
        event_callback=on_rate_limit_block,
        exempt_paths=["/", "/healthz", "/docs", "/openapi.json", "/stream", "/auth/session", "/auth/login", "/auth/logout"],
        exempt_predicate=is_authenticated_request,
    )




# Include Auth, Analyst, Sovereignty & Docs Routes
app.include_router(auth_router)
app.include_router(analyst_router)
app.include_router(sovereignty_router)
app.include_router(docs_router)




@app.get("/", summary="Root API discovery and status endpoint")
async def root():
    """Root discovery endpoint providing service status, metadata, and direct endpoint links."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
        "health": "/healthz",
        "endpoints": {
            "events": "/events",
            "analyst_ask": "/analyst/ask",
            "incidents": "/analyst/incidents",
            "audit": "/audit",
            "sovereignty": "/sovereignty/status",
            "devices": "/devices"
        }
    }


@app.get("/healthz", summary="Health check")
async def healthz():
    """Health check endpoint indicating API and DB status."""
    db_ok = await check_db_health()
    return {
        "status": "healthy" if db_ok else "degraded",
        "timestamp": datetime.now(UTC).isoformat(),
        "database": "connected" if db_ok else "unreachable",
        "version": settings.APP_VERSION
    }



deterministic_triage_agent = TriageAgent(provider=DeterministicOfflineProvider())


async def upgrade_event_with_llm(event_id: UUID | str, raw_event_dict: dict[str, Any]):
    """Asynchronously upgrades an event with full neural LLM reasoning without blocking ingestion."""
    try:
        llm_result = await triage_agent.triage_event(raw_event_dict)
        if not llm_result:
            return
        recommendations = response_advisor.recommend_actions(raw_event_dict)
        llm_result["recommendations"] = recommendations

        async with database.AsyncSessionLocal() as session:
            stmt = select(EventRecord).where(EventRecord.id == event_id)
            res = await session.execute(stmt)
            record = res.scalar_one_or_none()
            if not record:
                return

            record.analyst = llm_result
            if llm_result.get("severity"):
                record.severity = normalize_severity(llm_result["severity"], fallback=record.severity)

            await session.commit()
            await session.refresh(record)

            # Record audit entry for LLM upgrade
            try:
                await record_audit_entry(
                    session=session,
                    action_type="AI_TRIAGE_UPGRADED_LLM",
                    actor="AI_SOC_ANALYST",
                    model_used=llm_result.get("provider", "llm"),
                    verdict={
                        "summary_en": llm_result.get("narrative_en"),
                        "severity": record.severity,
                        "mitre": llm_result.get("mitre_technique")
                    },
                    input_event_id=record.id,
                    citations=llm_result.get("citations", []),
                    human_approved=False
                )
            except Exception as audit_err:
                logger.warning(f"Failed to record audit entry on LLM upgrade: {audit_err}")

            event_out = safe_event_from_record(record)
            await ws_manager.broadcast({
                "type": "event_enriched",
                "event": event_out.model_dump(mode="json")
            })
            logger.info(f"Asynchronously upgraded event {event_id} with {llm_result.get('provider')}")
    except Exception as e:
        logger.warning(f"Asynchronous LLM upgrade failed for event {event_id}: {e}")


from sensors.ratelimiter.limiter import SlidingWindowRateLimiter

_ingest_limiter = SlidingWindowRateLimiter(
    window_seconds=60,
    max_requests=max(1, settings.INGEST_MAX_EVENTS_PER_MIN),
    temp_block_seconds=30,
    extended_block_seconds=120,
)


@app.post(
    "/events",
    response_model=Event,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a new security event"
)
async def ingest_event(
    event_in: EventCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    """Ingest a security event from a sensor, run server-side triage & redaction,
    deduplicate rapid bursts atomically, persist to DB, and broadcast via WebSocket.
    """
    ingest_ip = extract_client_ip(request, default_host="127.0.0.1")
    ingest_decision = _ingest_limiter.evaluate(ingest_ip, "/events")
    if not ingest_decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=ingest_decision.message,
            headers={"Retry-After": str(ingest_decision.retry_after)},
        )
    clean_idem = idempotency_key.strip()[:128] if idempotency_key and idempotency_key.strip() else None

    analyst_payload: dict[str, Any] | None = None
    severity_val = event_in.severity.value
    should_async_upgrade = False
    raw_event_dict = None

    # Mandatory PII & credential scrubbing on both type and details before storage or AI ingestion
    scrubbed_type = redact_string(event_in.type)[:100]
    scrubbed_details = redact_data(event_in.details or {})
    fingerprint = _compute_event_fingerprint(
        event_in.source.value, scrubbed_type, scrubbed_details
    )
    if clean_idem:
        cached_idem = _recent_idempotency_keys.get(clean_idem)
        if cached_idem:
            cached_id, cached_fp, _cached_ts = cached_idem
            if cached_fp != fingerprint:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency-Key was already used with a different event payload.",
                )
            existing_idem = await db.get(EventRecord, cached_id)
            if existing_idem:
                return safe_event_from_record(existing_idem)

    scrubbed_details["fingerprint"] = fingerprint
    scrubbed_details["occurrence_count"] = 1
    scrubbed_details.pop("deduplicated", None)
    scrubbed_details.pop("last_seen", None)
    event_in.details = scrubbed_details

    # Alert-storm deduplication & persistence serialized per fingerprint shard (prevents concurrent race dupes)
    dedup_window = settings.ALERT_DEDUP_WINDOW_SEC
    fp_lock = _get_fp_lock(fingerprint)
    async with fp_lock:
        if dedup_window > 0:
            now_mono = time.monotonic()
            cached = _recent_fingerprints.get(fingerprint)
            if cached and (now_mono - cached[1]) <= dedup_window:
                prev_record = await db.get(EventRecord, cached[0])
                if prev_record:
                    updated_details = dict(prev_record.details or {})
                    updated_details["occurrence_count"] = int(updated_details.get("occurrence_count", 1)) + 1
                    updated_details["deduplicated"] = True
                    updated_details["last_seen"] = datetime.now(UTC).isoformat()
                    prev_record.details = updated_details
                    await db.commit()
                    await db.refresh(prev_record)
                    _recent_fingerprints[fingerprint] = (prev_record.id, now_mono)
                    if clean_idem:
                        _recent_idempotency_keys[clean_idem] = (prev_record.id, fingerprint, now_mono)
                    dedup_out = safe_event_from_record(prev_record)
                    target_ip = str(updated_details.get("source_ip") or updated_details.get("target_host") or "internal_lab")
                    try:
                        await correlate_and_persist_incidents(db, target_ip=target_ip)
                    except Exception as corr_err:
                        logger.warning(f"Incident correlation failed on dedup event: {corr_err}")
                    await ws_manager.broadcast({
                        "type": "event_updated",
                        "event": dedup_out.model_dump(mode="json")
                    })
                    return dedup_out
                else:
                    _recent_fingerprints.pop(fingerprint, None)

        # Always run server-side AI SOC Analyst triage (never trust caller-supplied analyst payloads)
        raw_event_dict = {
            "source": event_in.source.value,
            "severity": event_in.severity.value,
            "type": scrubbed_type,
            "details": scrubbed_details
        }
        is_neural_llm = not isinstance(triage_agent.provider, DeterministicOfflineProvider)

        try:
            active_fast_agent = deterministic_triage_agent if is_neural_llm else triage_agent
            triage_result = await active_fast_agent.triage_event(raw_event_dict)
            recommendations = response_advisor.recommend_actions(raw_event_dict)
            triage_result["recommendations"] = recommendations
            analyst_payload = triage_result

            # Reconcile severity if analyst upgraded it (validated against EventSeverity enum)
            if triage_result.get("severity"):
                severity_val = normalize_severity(
                    triage_result["severity"],
                    fallback=event_in.severity.value,
                )

            if is_neural_llm:
                should_async_upgrade = True
        except Exception as e:
            logger.warning(f"Fast triage on ingest skipped due to error: {e}")

        server_event_id = uuid4()
        record = EventRecord(
            id=server_event_id,
            ts=event_in.ts,
            source=event_in.source.value,
            severity=severity_val,
            type=scrubbed_type,
            details=event_in.details,
            analyst=analyst_payload
        )

        db.add(record)

        audit_committed = False
        if analyst_payload is not None and event_in.source != EventSource.ANALYST:
            try:
                await record_audit_entry(
                    session=db,
                    action_type="AI_TRIAGE_PERFORMED",
                    actor="AI_SOC_ANALYST",
                    model_used=analyst_payload.get("provider", "deterministic-offline-rag"),
                    verdict={
                        "summary_en": analyst_payload.get("narrative_en"),
                        "severity": severity_val,
                        "mitre": analyst_payload.get("mitre_technique")
                    },
                    input_event_id=server_event_id,
                    citations=analyst_payload.get("citations", []),
                    human_approved=False,
                    commit=True,
                )
                audit_committed = True
            except Exception as audit_err:
                logger.warning(f"Failed to record audit entry: {audit_err}")

        if not audit_committed:
            await db.commit()

        # Update dedup cache with bounded capacity
        if len(_recent_fingerprints) > 2000:
            now_m = time.monotonic()
            stale_fps = [k for k, (_, t0) in _recent_fingerprints.items() if now_m - t0 > max(dedup_window, 10)]
            for k in stale_fps:
                _recent_fingerprints.pop(k, None)
            if len(_recent_fingerprints) > 2000:
                _recent_fingerprints.clear()
        _recent_fingerprints[fingerprint] = (record.id, time.monotonic())
        if clean_idem:
            if len(_recent_idempotency_keys) > 2000:
                _recent_idempotency_keys.clear()
            _recent_idempotency_keys[clean_idem] = (record.id, fingerprint, time.monotonic())

    event_out = safe_event_from_record(record)
    target_ip = str(scrubbed_details.get("source_ip") or scrubbed_details.get("target_host") or "internal_lab")
    corr_key = (id(database.engine), target_ip)
    needs_correlation = severity_val in ("high", "critical") or corr_key in _SEEN_CORRELATION_IPS
    if len(_SEEN_CORRELATION_IPS) > 4096:
        _SEEN_CORRELATION_IPS.clear()
    _SEEN_CORRELATION_IPS.add(corr_key)
    if needs_correlation:
        try:
            await correlate_and_persist_incidents(db, target_ip=target_ip)
        except Exception as corr_err:
            logger.warning(f"Incident correlation failed on ingest: {corr_err}")

    # Broadcast to live WebSocket clients
    event_dict = event_out.model_dump(mode="json")
    await ws_manager.broadcast({
        "type": "new_event",
        "event": event_dict
    })

    # Trigger asynchronous background upgrade if neural LLM is active
    if should_async_upgrade and raw_event_dict:
        _track_task(asyncio.create_task(upgrade_event_with_llm(record.id, raw_event_dict)))

    return event_out


@app.get(
    "/events",
    response_model=EventListResponse,
    summary="List and filter security events"
)
async def list_events(
    source: EventSource | None = Query(None, description="Filter by event source"),
    severity: EventSeverity | None = Query(None, description="Filter by severity level"),
    event_type: str | None = Query(None, alias="type", description="Filter by event type"),
    start_time: datetime | None = Query(None, description="Filter events ts >= start_time (ISO 8601)"),
    end_time: datetime | None = Query(None, description="Filter events ts <= end_time (ISO 8601)"),
    limit: int = Query(50, ge=1, le=500, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Query and filter paginated events from Postgres."""
    # Build query
    query = select(EventRecord)

    if source:
        query = query.where(EventRecord.source == source.value)
    if severity:
        query = query.where(EventRecord.severity == severity.value)
    if event_type:
        query = query.where(EventRecord.type == event_type)
    if start_time:
        query = query.where(EventRecord.ts >= start_time)
    if end_time:
        query = query.where(EventRecord.ts <= end_time)

    # Count total matching efficiently without subquery overhead on unfiltered queries
    has_filters = any((source, severity, event_type, start_time, end_time))
    if has_filters:
        count_query = select(func.count()).select_from(query.subquery())
    else:
        count_query = select(func.count(EventRecord.id))
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Retrieve paginated items ordered newest first
    items_query = query.order_by(desc(EventRecord.ts)).limit(limit).offset(offset)
    result = await db.execute(items_query)
    records = result.scalars().all()

    events = [safe_event_from_record(rec) for rec in records]

    return EventListResponse(
        total=total,
        limit=limit,
        offset=offset,
        events=events
    )


@app.get(
    "/events/{event_id}",
    response_model=Event,
    summary="Retrieve a single event by UUID"
)
async def get_event(
    event_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Fetch event details by ID."""
    stmt = select(EventRecord).where(EventRecord.id == event_id)
    result = await db.execute(stmt)
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event with id '{event_id}' not found"
        )

    return safe_event_from_record(record)


@app.post(
    "/demo/reset",
    summary="Reset demo state to clean slate"
)
async def reset_demo(
    db: AsyncSession = Depends(get_db),
    operator_principal: str = Depends(verify_api_key),
):
    """Clear events, incidents, and demo IP blocks while preserving hash-chained audit history."""
    cleared_events = (await db.execute(select(func.count(EventRecord.id)))).scalar_one()
    cleared_incidents = (await db.execute(select(func.count(IncidentRecord.id)))).scalar_one()
    cleared_blocks = (await db.execute(select(func.count(BlockedIPRecord.ip)))).scalar_one()
    await db.execute(delete(EventRecord))
    await db.execute(delete(IncidentRecord))
    await db.execute(delete(BlockedIPRecord))
    if HAS_RATE_LIMITER:
        default_limiter.reset()
        default_limiter._load_env_lists()
    await record_audit_entry(
        session=db,
        action_type="DEMO_STATE_RESET",
        actor=f"HUMAN_OPERATOR ({operator_principal})",
        model_used="SYSTEM_CONTROL",
        verdict={
            "cleared_events": int(cleared_events),
            "cleared_incidents": int(cleared_incidents),
            "cleared_blocked_ips": int(cleared_blocks),
            "audit_preserved": True,
            "note": "Audit trail preserved in append-only hash chain across demo reset.",
        },
        human_approved=True,
        operator_id=operator_principal,
        commit=True,
    )
    _recent_fingerprints.clear()
    _recent_idempotency_keys.clear()
    _SEEN_CORRELATION_IPS.clear()
    await ws_manager.broadcast({"type": "demo_reset"})
    return {
        "status": "ok",
        "message": "Demo state reset cleanly (hash-chained audit history preserved).",
        "cleared_events": int(cleared_events),
        "cleared_incidents": int(cleared_incidents),
        "cleared_blocked_ips": int(cleared_blocks),
        "audit_preserved": True,
    }


_SEV_SCORE = {"critical": 4, "high": 3, "medium": 2, "low": 1, "info": 0}


async def _refresh_device_security_intel(db: AsyncSession) -> None:
    """Correlate DB alerts, active incidents, and denylist records with discovered LAN IPs."""
    intel_map: dict[str, dict[str, Any]] = {}

    def _slot(raw_ip: str) -> dict[str, Any] | None:
        cleaned = str(raw_ip or "").strip()
        if not cleaned:
            return None
        norm_ip, _ = ws_manager.normalize_client_ip(cleaned)
        return intel_map.setdefault(
            norm_ip,
            {
                "correlated_alerts_count": 0,
                "alerts_as_source": 0,
                "alerts_as_target": 0,
                "highest_alert_severity": "",
                "active_incident_id": None,
                "is_blocked": False,
                "event_cves": [],
            },
        )

    try:
        ev_rows = (
            await db.execute(select(EventRecord).order_by(desc(EventRecord.ts)).limit(250))
        ).scalars().all()
        for ev in ev_rows:
            details = ev.details if isinstance(ev.details, dict) else {}
            src_ip = str(details.get("source_ip") or "").strip()
            tgt_ip = str(details.get("target_ip") or details.get("target_host") or details.get("host") or "").strip()
            ev_sev = str(ev.severity or "info").lower()

            for ip_val, is_target in ((src_ip, ev.source == "scanner"), (tgt_ip, True)):
                if not ip_val:
                    continue
                entry = _slot(ip_val)
                if entry is None:
                    continue
                entry["correlated_alerts_count"] += 1
                if is_target:
                    entry["alerts_as_target"] += 1
                else:
                    entry["alerts_as_source"] += 1
                cur_sev = entry["highest_alert_severity"]
                if _SEV_SCORE.get(ev_sev, 0) > _SEV_SCORE.get(cur_sev, -1):
                    entry["highest_alert_severity"] = ev_sev
                cve_id = details.get("cve_id")
                if cve_id and not any(c.get("cve_id") == cve_id for c in entry["event_cves"]):
                    entry["event_cves"].append({
                        "cve_id": str(cve_id),
                        "name": str(details.get("cve_name") or cve_id),
                        "severity": ev_sev,
                        "cvss": details.get("cvss"),
                        "port": details.get("port") or details.get("target_port"),
                        "mitigation": str(details.get("mitigation") or ""),
                    })

        inc_rows = (
            await db.execute(select(IncidentRecord).where(IncidentRecord.status == "ACTIVE"))
        ).scalars().all()
        for inc in inc_rows:
            entry = _slot(inc.source_ip)
            if entry is not None and entry["active_incident_id"] is None:
                entry["active_incident_id"] = inc.incident_id

        blk_rows = (
            await db.execute(select(BlockedIPRecord).where(BlockedIPRecord.active.is_(True)))
        ).scalars().all()
        for blk in blk_rows:
            entry = _slot(blk.ip)
            if entry is not None:
                entry["is_blocked"] = True

        lbl_rows = (
            await db.execute(
                select(SystemSettingRecord).where(SystemSettingRecord.key.like("device_label:%"))
            )
        ).scalars().all()
        ws_manager.set_custom_labels({row.key: row.value for row in lbl_rows if row.value})
    except Exception as exc:
        logger.debug(f"Could not correlate DB telemetry with devices: {exc}")

    ws_manager.set_db_ip_intel(intel_map)


@app.get(
    "/devices",
    response_model=ConnectedDeviceListResponse,
    tags=["Connected Devices"],
    summary="List all currently and recently connected devices and LAN assets"
)
async def list_connected_devices(
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_api_key),
):
    """Returns unified inventory of active console sessions and discovered LAN assets with risk assessment."""
    await _refresh_device_security_intel(db)
    return ws_manager.get_network_summary()


@app.post(
    "/devices/scan",
    response_model=ConnectedDeviceListResponse,
    tags=["Connected Devices"],
    summary="Trigger an immediate on-demand LAN sweep and device refresh"
)
async def trigger_lan_scan(
    db: AsyncSession = Depends(get_db),
    _: None = Depends(verify_api_key),
):
    """Performs an immediate subnet sweep, port/CVE posture probe, DB correlation, and broadcasts updates."""
    await _refresh_device_security_intel(db)
    await ws_manager.scan_and_refresh_lan(broadcast_after=True, active_port_scan=True)
    return ws_manager.get_network_summary()


@app.put(
    "/devices/label",
    response_model=ConnectedDeviceListResponse,
    tags=["Connected Devices"],
    summary="Save or clear a persistent custom nickname for a connected device",
)
async def set_device_label(
    payload: DeviceLabelRequest,
    db: AsyncSession = Depends(get_db),
    operator_principal: str = Depends(verify_api_key),
):
    """Persist operator-assigned device nickname (keyed by MAC when available, else IP)."""
    label_key = normalize_device_label_key(
        mac_address=payload.mac_address,
        ip_address=payload.ip_address,
    )
    if not label_key:
        raise HTTPException(
            status_code=422,
            detail="Provide a valid mac_address or ip_address to label a device.",
        )

    existing = (
        await db.execute(select(SystemSettingRecord).where(SystemSettingRecord.key == label_key))
    ).scalar_one_or_none()
    if payload.label:
        if existing is None:
            db.add(SystemSettingRecord(key=label_key, value=payload.label, updated_at=datetime.now(UTC)))
        else:
            existing.value = payload.label
            existing.updated_at = datetime.now(UTC)
    elif existing is not None:
        await db.delete(existing)

    await db.commit()
    ws_manager.update_custom_label(label_key, payload.label)
    await record_audit_entry(
        session=db,
        action_type="DEVICE_LABEL_UPDATED",
        actor=f"HUMAN_OPERATOR ({operator_principal})",
        model_used="SYSTEM_CONTROL",
        verdict={"key": label_key, "label": payload.label or None, "cleared": not bool(payload.label)},
        human_approved=True,
        operator_id=operator_principal,
        commit=True,
    )
    await _refresh_device_security_intel(db)
    await ws_manager.broadcast_device_update()
    return ws_manager.get_network_summary()


@app.post(
    "/devices/register",
    tags=["Connected Devices"],
    summary="Register or refresh a connected device over HTTP"
)
async def register_device_http(
    payload: DeviceRegisterRequest,
    request: Request,
    _: None = Depends(verify_api_key),
):
    """Registers a client device session over HTTP."""
    client_ip = extract_client_ip(request, default_host="127.0.0.1")
    ua = payload.user_agent or request.headers.get("user-agent", "")
    sec_ch_model = (request.headers.get("sec-ch-ua-model") or "").strip().strip('"')

    device = await ws_manager.register_device_http(
        device_id=payload.device_id,
        device_name=payload.device_name,
        client_ip=client_ip,
        user_agent=ua,
        device_model=payload.device_model or sec_ch_model,
    )
    return {
        "status": "ok",
        "device": device,
        "total_connected": len(ws_manager.get_active_devices())
    }


@app.websocket("/stream")
async def event_stream(websocket: WebSocket):
    """WebSocket endpoint broadcasting newly ingested events and connected device state in real-time."""
    if not verify_ws_api_key(websocket):
        await websocket.close(code=1008, reason="Unauthorized")
        return

    client_ip = extract_client_ip(websocket, default_host="127.0.0.1")
    user_agent = websocket.headers.get("user-agent", "")
    ws_ch_model = (websocket.headers.get("sec-ch-ua-model") or "").strip().strip('"')

    await ws_manager.connect(websocket, client_ip=client_ip, user_agent=user_agent)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping" or '"ping"' in data:
                await ws_manager.heartbeat(websocket)
                await websocket.send_text("pong")
                continue

            try:
                msg = json.loads(data)
                mtype = msg.get("type")
                if mtype == "register_device":
                    await ws_manager.register_device(
                        websocket=websocket,
                        device_id=msg.get("device_id"),
                        device_name=msg.get("device_name"),
                        client_ip=client_ip,
                        user_agent=msg.get("user_agent") or user_agent,
                        device_model=msg.get("device_model") or ws_ch_model,
                    )
                elif mtype == "heartbeat":
                    await ws_manager.heartbeat(websocket, device_id=msg.get("device_id"))
                    await websocket.send_text("pong")
            except Exception:
                pass
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket)
    except Exception as e:
        logger.debug(f"WebSocket client error: {e}")
        await ws_manager.disconnect(websocket)


