"""
Prohori AI - Asset Discovery Sensor Service
DEFENSIVE LAB-SCOPED COMPONENT.
Scans strictly allowlisted internal hosts, discovers active services,
enriches findings with CVE vulnerabilities, and emits security events to the Prohori Event API.
"""

import asyncio
import logging
import os
import secrets
from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from pydantic import BaseModel, Field, field_validator

from sensors.ip_utils import extract_client_ip
from sensors.ratelimiter.limiter import SlidingWindowRateLimiter

from .guard import TargetNotAllowlistedError, allowlist_guard
from .scanner import scan_target

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [DISCOVERY] %(message)s")
logger = logging.getLogger("prohori.discovery")

_background_tasks: set[asyncio.Task[Any]] = set()
_FAILED_DISCOVERY_QUEUE: deque[dict[str, Any]] = deque(maxlen=200)
_EMIT_STATUS: dict[str, Any] = {
    "last_emit_status": "never",
    "last_emit_at": None,
    "last_emit_error": None,
}
_scan_limiter = SlidingWindowRateLimiter(
    window_seconds=int(os.getenv("DISCOVERY_SCAN_WINDOW_SEC", "60")),
    max_requests=int(os.getenv("DISCOVERY_SCAN_MAX_REQUESTS", "10")),
    temp_block_seconds=60,
    extended_block_seconds=300,
)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    configured = (os.getenv("PROHORI_API_KEY") or "").strip()
    demo_mode = os.getenv("DEMO_MODE", "false").strip().lower() in ("1", "true", "yes")
    if not configured and not demo_mode:
        raise RuntimeError(
            "SECURITY FAILURE (Discovery Sensor): PROHORI_API_KEY must be set unless DEMO_MODE=true."
        )
    flush_task = asyncio.create_task(_background_discovery_flusher())
    try:
        yield
    finally:
        flush_task.cancel()
        try:
            await flush_task
        except asyncio.CancelledError:
            pass
    pending = list(_background_tasks)
    for task in pending:
        task.cancel()
    if pending:
        await asyncio.gather(*pending, return_exceptions=True)


app = FastAPI(
    title="Prohori Asset Discovery Sensor",
    description="Defensive network asset and vulnerability discovery for authorized lab targets",
    version="0.1.0",
    lifespan=_lifespan,
)

EVENT_API_URL = os.getenv("EVENT_API_URL", "http://localhost:8000")


async def verify_discovery_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key")
) -> None:
    """Fail-closed X-API-Key check matching core Event API (requires DEMO_MODE=true when key unset)."""
    configured = (os.getenv("PROHORI_API_KEY") or "").strip()
    if not configured:
        if os.getenv("DEMO_MODE", "false").strip().lower() in ("1", "true", "yes"):
            return
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: PROHORI_API_KEY is not configured.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    if not x_api_key or not secrets.compare_digest(x_api_key, configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header. Access denied.",
            headers={"WWW-Authenticate": "ApiKey"}
        )


class ScanRequest(BaseModel):
    target: str = Field(..., max_length=255, description="Target hostname or IP (MUST be on defensive allowlist)")
    ports: list[int] | None = Field(None, max_length=100, description="Optional custom port list to probe (1-65535)")

    @field_validator("ports")
    @classmethod
    def validate_ports(cls, v: list[int] | None):
        if v is not None:
            for p in v:
                if not (1 <= p <= 65535):
                    raise ValueError(f"Port {p} is out of valid range (1-65535).")
        return v


async def _post_discovery_payload(client: httpx.AsyncClient, url: str, payload: dict[str, Any], headers: dict[str, str]) -> bool:
    for attempt in range(2):
        try:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code in (200, 201):
                _EMIT_STATUS["last_emit_status"] = "ok"
                _EMIT_STATUS["last_emit_at"] = datetime.now(UTC).isoformat()
                _EMIT_STATUS["last_emit_error"] = None
                return True
            _EMIT_STATUS["last_emit_status"] = "error"
            _EMIT_STATUS["last_emit_at"] = datetime.now(UTC).isoformat()
            _EMIT_STATUS["last_emit_error"] = f"HTTP {resp.status_code}"
        except Exception as e:
            _EMIT_STATUS["last_emit_status"] = "error"
            _EMIT_STATUS["last_emit_at"] = datetime.now(UTC).isoformat()
            _EMIT_STATUS["last_emit_error"] = str(e)
            if attempt == 0:
                await asyncio.sleep(0.3)
    return False


_SPOOL_FLUSH_SECONDS = max(0.5, float(os.getenv("PROHORI_SPOOL_FLUSH_SECONDS", "5.0")))


async def _background_discovery_flusher() -> None:
    while True:
        await asyncio.sleep(_SPOOL_FLUSH_SECONDS)
        if _FAILED_DISCOVERY_QUEUE:
            url = f"{EVENT_API_URL.rstrip('/')}/events"
            headers = {"Content-Type": "application/json"}
            api_key = (os.getenv("PROHORI_API_KEY") or "").strip()
            if api_key:
                headers["X-API-Key"] = api_key
            batch: list[dict[str, Any]] = []
            while _FAILED_DISCOVERY_QUEUE:
                batch.append(_FAILED_DISCOVERY_QUEUE.popleft())
            async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
                for idx, payload in enumerate(batch):
                    if not await _post_discovery_payload(client, url, payload, headers):
                        for rem in batch[idx:]:
                            _FAILED_DISCOVERY_QUEUE.append(rem)
                        break


async def emit_discovery_events(scan_results: dict):
    """Emit open_port and cve_match events to Event API with retry and queue tracking."""
    target = scan_results["target"]
    url = f"{EVENT_API_URL.rstrip('/')}/events"
    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("PROHORI_API_KEY")
    if api_key:
        headers["X-API-Key"] = api_key

    pending_payloads: list[dict[str, Any]] = []
    while _FAILED_DISCOVERY_QUEUE:
        pending_payloads.append(_FAILED_DISCOVERY_QUEUE.popleft())

    for svc in scan_results["services"]:
        pending_payloads.append({
            "source": "scanner",
            "severity": "low",
            "type": "open_port",
            "details": {
                "target_host": target,
                "port": svc["port"],
                "protocol": svc["protocol"],
                "service": svc["service"],
                "banner": svc["banner"],
                "allowlist_verified": True,
                "ts": datetime.now(UTC).isoformat(),
            },
        })
        for cve in svc.get("cve_matches", []):
            pending_payloads.append({
                "source": "scanner",
                "severity": cve["severity"],
                "type": "cve_match",
                "details": {
                    "target_host": target,
                    "port": svc["port"],
                    "service": svc["service"],
                    "cve_id": cve["cve_id"],
                    "cve_name": cve["name"],
                    "cvss": cve["cvss"],
                    "description": cve["description"],
                    "mitigation": cve["mitigation"],
                    "matched_banner": cve["matched_banner"],
                    "ts": datetime.now(UTC).isoformat(),
                },
            })

    async with httpx.AsyncClient(timeout=4.0, trust_env=False) as client:
        for idx, payload in enumerate(pending_payloads):
            ok = await _post_discovery_payload(client, url, payload, headers)
            if not ok:
                logger.error(f"Failed emitting discovery event '{payload.get('type')}' to {url}; queueing.")
                for rem in pending_payloads[idx:]:
                    _FAILED_DISCOVERY_QUEUE.append(rem)
                break


@app.post("/scan", summary="Perform defensive port & vulnerability scan on allowlisted host")
async def execute_scan(
    req: ScanRequest,
    request: Request,
    _: None = Depends(verify_discovery_api_key),
):
    """Initiates port discovery and CVE matching on target host.

    Target MUST be within configured allowlist or request is refused.
    Protected by per-IP rate limiting to prevent scan abuse.
    """
    client_ip = extract_client_ip(request, default_host="127.0.0.1")
    decision = _scan_limiter.evaluate(client_ip, "/scan")
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=decision.message,
            headers={"Retry-After": str(decision.retry_after)},
        )
    try:
        results = await scan_target(req.target, req.ports)
        # Track asynchronously forwarded findings cleanly
        task = asyncio.create_task(emit_discovery_events(results))
        _background_tasks.add(task)
        task.add_done_callback(_background_tasks.discard)
        return results
    except TargetNotAllowlistedError as e:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        ) from e
    except Exception:
        logger.exception("Error during defensive asset scan")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Scan failed due to an internal error."
        ) from None


@app.get("/allowlist", summary="View configured target allowlist")
async def get_allowlist(_: None = Depends(verify_discovery_api_key)):
    return {
        "status": "enforced",
        "configured_allowlist": allowlist_guard.allowlist_raw,
        "policy": "DEFENSIVE_LAB_ONLY",
        "description": "Scans targeting any host or subnet not listed above are rejected with 403 Forbidden."
    }


@app.get("/healthz")
async def healthz():
    return {
        "status": "ok",
        "sensor": "discovery",
        "allowlist_enforced": True,
        "last_emit_status": _EMIT_STATUS["last_emit_status"],
        "last_emit_at": _EMIT_STATUS["last_emit_at"],
        "last_emit_error": _EMIT_STATUS["last_emit_error"],
        "queued_events": len(_FAILED_DISCOVERY_QUEUE),
    }

