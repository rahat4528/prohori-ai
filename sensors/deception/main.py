"""
Prohori AI - Deception Sensor (Simulated Honeypot)
DEFENSIVE SCOPE NOTICE:
This sensor is purely simulated for our own lab environment.
It NEVER executes real commands, NEVER touches host storage/networking,
and NEVER integrates with real credentials or systems.
All actions are static simulations designed to attract and record attacker telemetry.
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import secrets
import tempfile
from collections import deque
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Form, Request, status
from fastapi.responses import HTMLResponse, JSONResponse

from sensors.ip_utils import extract_client_ip

from .config import deception_settings
from .tracker import InteractionTracker

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] [DECEPTION] %(message)s")
logger = logging.getLogger("prohori.deception")

_SPOOL_FLUSH_SECONDS = max(0.5, float(os.getenv("PROHORI_SPOOL_FLUSH_SECONDS", "5.0")))


async def _background_spool_flusher() -> None:
    while True:
        await asyncio.sleep(_SPOOL_FLUSH_SECONDS)
        if _FAILED_EVENT_QUEUE or _QUEUE_FILE_PATH.exists():
            try:
                await emit_security_event(None)
            except Exception as exc:
                logger.debug(f"Background deception spool flush deferred: {exc}")


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    flush_task = asyncio.create_task(_background_spool_flusher())
    try:
        yield
    finally:
        flush_task.cancel()
        try:
            await flush_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Prohori Deception Sensor (Simulated Decoy)",
    description="Simulated decoy surface for authorized defensive telemetry",
    version="0.1.0",
    lifespan=_lifespan,
)

tracker = InteractionTracker(
    window_seconds=deception_settings.BRUTE_FORCE_WINDOW_SEC,
    threshold=deception_settings.BRUTE_FORCE_THRESHOLD
)
_background_tasks: set[asyncio.Task[Any]] = set()
_FAILED_EVENT_QUEUE: deque[dict[str, Any]] = deque(maxlen=200)
_QUEUE_FILE_PATH = Path(os.getenv("DECEPTION_QUEUE_FILE", str(Path(tempfile.gettempdir()) / "prohori_deception_spool.json")))
_EMIT_STATUS: dict[str, Any] = {
    "last_emit_status": "never",
    "last_emit_at": None,
    "last_emit_error": None,
}


def _load_spool_into_queue() -> None:
    try:
        if _QUEUE_FILE_PATH.exists():
            raw = json.loads(_QUEUE_FILE_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                for item in raw[-200:]:
                    if isinstance(item, dict):
                        _FAILED_EVENT_QUEUE.append(item)
    except Exception as exc:
        logger.warning(f"Could not read persisted deception spool file {_QUEUE_FILE_PATH}: {exc}")


def _persist_queue_to_spool() -> None:
    try:
        _QUEUE_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = list(_FAILED_EVENT_QUEUE)
        if payload:
            _QUEUE_FILE_PATH.write_text(json.dumps(payload), encoding="utf-8")
        elif _QUEUE_FILE_PATH.exists():
            _QUEUE_FILE_PATH.unlink()
    except Exception as exc:
        logger.warning(f"Could not persist deception spool file {_QUEUE_FILE_PATH}: {exc}")


_load_spool_into_queue()
_EPHEMERAL_CRED_SALT = secrets.token_bytes(16)
_COMMON_WEAK_PASSWORDS = {
    "1234",
    "12345",
    "123456",
    "12345678",
    "password",
    "admin",
    "root",
    "qwerty",
    "letmein",
    "welcome",
    "pass123",
    "admin123",
    "test",
    "guest",
}


def summarize_credential_attempt(raw_password: str | None) -> dict[str, Any]:
    """Produce non-reversible metadata about attempted credentials without storing plaintext."""
    if not raw_password:
        return {
            "password_length": 0,
            "password_classes": [],
            "password_is_common": False,
            "password_fingerprint": None,
        }
    classes: list[str] = []
    if any(ch.islower() for ch in raw_password):
        classes.append("lower")
    if any(ch.isupper() for ch in raw_password):
        classes.append("upper")
    if any(ch.isdigit() for ch in raw_password):
        classes.append("digit")
    if any(not ch.isalnum() for ch in raw_password):
        classes.append("symbol")
    fp = hmac.new(_EPHEMERAL_CRED_SALT, raw_password.encode("utf-8", errors="ignore"), hashlib.sha256).hexdigest()[:16]
    return {
        "password_length": len(raw_password),
        "password_classes": classes,
        "password_is_common": raw_password.lower() in _COMMON_WEAK_PASSWORDS,
        "password_fingerprint": fp,
    }

HTML_LOGIN_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Prohori Internal Portal (Lab Gateway)</title>
  <style>
    body { background-color: #0d1117; color: #c9d1d9; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; }
    .card { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 32px; width: 340px; box-shadow: 0 8px 24px rgba(0,0,0,0.5); }
    h2 { color: #58a6ff; font-size: 20px; margin-top: 0; text-align: center; }
    .notice { font-size: 11px; color: #8b949e; text-align: center; margin-bottom: 20px; }
    label { font-size: 13px; font-weight: 500; display: block; margin-bottom: 6px; }
    input[type="text"], input[type="password"] { width: 100%; box-sizing: border-box; padding: 8px 12px; margin-bottom: 16px; background: #0d1117; border: 1px solid #30363d; color: #fff; border-radius: 6px; }
    button { width: 100%; padding: 10px; background: #238636; color: #fff; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; }
    button:hover { background: #2ea043; }
    .footer { font-size: 10px; color: #484f58; text-align: center; margin-top: 20px; }
  </style>
</head>
<body>
  <div class="card">
    <h2>Secure Administration Portal</h2>
    <div class="notice">Authorized Access Only &bull; Node: DIU-LAB-PROHORI-01</div>
    <form action="/login" method="POST">
      <label for="username">Username / Email</label>
      <input type="text" id="username" name="username" placeholder="admin" required autofocus>
      <label for="password">Password</label>
      <input type="password" id="password" name="password" required>
      <button type="submit">Sign In</button>
    </form>
    <div class="footer">Protected by Prohori Sentinel AI Deception Fabric</div>
  </div>
</body>
</html>
"""


def _build_event_api_url() -> str:
    raw = (deception_settings.EVENT_API_URL or "http://127.0.0.1:8000").strip().rstrip("/")
    if not raw.startswith(("http://", "https://")):
        # Bare non-local hostnames (e.g. Render service host) use HTTPS; internal Docker hostnames use HTTP
        if "." in raw and not raw.startswith(("127.", "localhost")):
            return f"https://{raw}/events"
        return f"http://{raw}/events"
    return f"{raw}/events"


async def emit_security_event(event_payload: dict | None):
    """Forward detected interaction to the Event API with retry/backoff and bounded queue buffering."""
    url = _build_event_api_url()
    headers = {"Content-Type": "application/json"}
    api_key = os.getenv("PROHORI_API_KEY")
    if api_key:
        headers["X-API-Key"] = api_key

    pending: list[dict[str, Any]] = []
    if not _FAILED_EVENT_QUEUE and _QUEUE_FILE_PATH.exists():
        _load_spool_into_queue()
    while _FAILED_EVENT_QUEUE:
        pending.append(_FAILED_EVENT_QUEUE.popleft())
    if event_payload is not None:
        pending.append(event_payload)
    if not pending:
        return
    for idx, payload in enumerate(pending):
        delivered = False
        last_err: str | None = None
        for attempt, delay in enumerate((0.0, 0.4, 1.2)):
            if delay > 0:
                await asyncio.sleep(delay)
            try:
                async with httpx.AsyncClient(timeout=3.0, trust_env=False) as client:
                    resp = await client.post(url, json=payload, headers=headers)
                    if resp.status_code in (200, 201):
                        logger.info(f"Emitted event to API: {payload.get('type')} ({payload.get('severity')})")
                        _EMIT_STATUS["last_emit_status"] = "ok"
                        _EMIT_STATUS["last_emit_at"] = datetime.now(UTC).isoformat()
                        _EMIT_STATUS["last_emit_error"] = None
                        delivered = True
                        break
                    last_err = f"HTTP {resp.status_code}"
                    logger.warning(f"Event API returned HTTP {resp.status_code} (attempt {attempt + 1})")
            except Exception as e:
                last_err = str(e)
                logger.warning(f"Attempt {attempt + 1} failed reaching Event API at {url}: {e}")
        if not delivered:
            _EMIT_STATUS["last_emit_status"] = "error"
            _EMIT_STATUS["last_emit_at"] = datetime.now(UTC).isoformat()
            _EMIT_STATUS["last_emit_error"] = last_err or "Delivery failed"
            logger.error(f"Dropping to retry queue after delivery failure to {url}: {payload.get('type')}")
            for remaining in pending[idx:]:
                _FAILED_EVENT_QUEUE.append(remaining)
            break
    _persist_queue_to_spool()


def get_client_ip(request: Request) -> str:
    """Extract client IP safely (only trusting X-Forwarded-For from TRUSTED_PROXY_IPS)."""
    return extract_client_ip(request, default_host="127.0.0.1")


@app.get("/", response_class=HTMLResponse)
@app.get("/login", response_class=HTMLResponse)
async def login_surface():
    """Present fake decoy login interface."""
    return HTMLResponse(content=HTML_LOGIN_PAGE, status_code=200)


@app.post("/login")
@app.post("/wp-login.php")
@app.post("/api/v1/auth")
@app.post("/api/login")
async def simulated_login_attempt(
    request: Request,
    username: str | None = Form(None),
    password: str | None = Form(None)
):
    """Simulated login handler.

    Accepts any credentials, introduces realistic hesitation, logs telemetry,
    and returns a simulated static rejection.
    NEVER authenticates or executes commands.
    """
    client_ip = get_client_ip(request)
    user_agent = request.headers.get("user-agent", "Unknown")
    path = request.url.path

    # If payload is JSON rather than form-data:
    if not username and not password:
        try:
            body = await request.json()
            username = body.get("username") or body.get("user") or body.get("email")
            password = body.get("password") or body.get("pass")
        except Exception:
            pass

    username = str(username or "<unspecified>")[:256]
    cred_summary = summarize_credential_attempt(password if isinstance(password, str) else None)
    user_agent = str(user_agent)[:256]

    # Track attempts from this IP to detect brute-force patterns
    attempt_count, is_brute_force = tracker.record_attempt(client_ip)

    event_type = "brute_force_suspected" if is_brute_force else "login_attempt"
    severity = "high" if is_brute_force else "medium"

    event_payload = {
        "source": "honeypot",
        "severity": severity,
        "type": event_type,
        "details": {
            "source_ip": client_ip,
            "username_tried": username,
            **cred_summary,
            "user_agent": user_agent,
            "target_path": path,
            "attempts_in_window": attempt_count,
            "window_seconds": deception_settings.BRUTE_FORCE_WINDOW_SEC,
            "simulated_surface": "fake_admin_login",
            "ts": datetime.now(UTC).isoformat()
        }
    }

    # Simulate realistic authentication processing time
    await asyncio.sleep(deception_settings.SIMULATED_DELAY_SEC)

    # Emit telemetry asynchronously while holding task reference
    task = asyncio.create_task(emit_security_event(event_payload))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "status": "error",
            "message": "Invalid credentials or unauthorized terminal.",
            "error_code": "AUTH_FAILED_ERR_9104"
        }
    )


@app.get("/admin")
@app.get("/.env")
@app.get("/phpmyadmin")
@app.get("/actuator/health")
@app.get("/backup.sql")
async def simulated_recon_trap(request: Request):
    """Simulated trap endpoint for reconnaissance scanners."""
    client_ip = get_client_ip(request)
    user_agent = request.headers.get("user-agent", "Unknown")
    path = request.url.path

    event_payload = {
        "source": "honeypot",
        "severity": "low",
        "type": "recon_probe",
        "details": {
            "source_ip": client_ip,
            "target_path": path,
            "user_agent": user_agent,
            "simulated_surface": "decoy_path_trap",
            "ts": datetime.now(UTC).isoformat()
        }
    }

    task = asyncio.create_task(emit_security_event(event_payload))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Resource not found"}
    )


@app.get("/healthz")
async def healthz():
    return {
        "status": "ok",
        "sensor": "deception",
        "mode": "simulated_isolated",
        "last_emit_status": _EMIT_STATUS["last_emit_status"],
        "last_emit_at": _EMIT_STATUS["last_emit_at"],
        "last_emit_error": _EMIT_STATUS["last_emit_error"],
        "queued_events": len(_FAILED_EVENT_QUEUE),
    }


@app.api_route("/{probe_path:path}", methods=["GET", "POST", "PUT", "DELETE", "HEAD", "OPTIONS"])
async def catch_all_decoy_probe(request: Request, probe_path: str):
    """Log arbitrary scanner/crawler probe paths while returning a standard 404 (P2-10)."""
    client_ip = get_client_ip(request)
    user_agent = str(request.headers.get("user-agent", "Unknown"))[:256]
    event_payload = {
        "source": "honeypot",
        "severity": "low",
        "type": "recon_probe",
        "details": {
            "source_ip": client_ip,
            "target_path": f"/{probe_path[:200]}",
            "method": request.method,
            "user_agent": user_agent,
            "simulated_surface": "catch_all_trap",
            "ts": datetime.now(UTC).isoformat(),
        },
    }
    task = asyncio.create_task(emit_security_event(event_payload))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Resource not found"},
    )

