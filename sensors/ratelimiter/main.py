"""
Prohori AI - Standalone API Abuse Guard Service (Reverse Proxy / Edge Filter)
DEFENSIVE LAB COMPONENT.
Intercepts incoming HTTP and WebSocket `/stream` traffic, enforces sliding-window rate limits
and escalation, emits security events to the Prohori Event API, and enforces bounded request sizes.
"""

import asyncio
import logging
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import anyio
import httpx
import websockets
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

from sensors.ip_utils import extract_client_ip

from .limiter import build_configured_limiter
from .middleware import RateLimitMiddleware, flush_ratelimiter_spool, load_ratelimiter_spool

logger = logging.getLogger("prohori.ratelimiter.proxy")

HOP_BY_HOP_HEADERS = {
    "host",
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "content-length",
}

UPSTREAM_URL = os.getenv("UPSTREAM_URL", "http://api:8000")
EVENT_API_URL = os.getenv("EVENT_API_URL", "http://api:8000")
MAX_PROXY_BODY_BYTES = int(os.getenv("MAX_PROXY_BODY_BYTES", str(1024 * 1024)))
_SPOOL_FLUSH_SECONDS = max(0.5, float(os.getenv("PROHORI_SPOOL_FLUSH_SECONDS", "5.0")))
_SPOOL_PATH = Path(
    os.getenv("RATELIMITER_QUEUE_FILE", str(Path(tempfile.gettempdir()) / "prohori_ratelimiter_spool.json"))
)

# Unified limiter factory shared with API default_limiter
limiter = build_configured_limiter(default_max_requests=60)

_EMIT_STATUS: dict[str, Any] = {
    "last_emit_status": "never",
    "last_emit_at": None,
    "last_emit_error": None,
}


async def _background_spool_flusher() -> None:
    while True:
        await asyncio.sleep(_SPOOL_FLUSH_SECONDS)
        if _SPOOL_PATH.exists():
            try:
                await flush_ratelimiter_spool(EVENT_API_URL, _EMIT_STATUS, _SPOOL_PATH)
            except Exception as exc:
                logger.debug(f"Background ratelimiter spool flush deferred: {exc}")


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    task = asyncio.create_task(_background_spool_flusher())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="Prohori API Abuse Guard Service",
    description="Protective defensive edge filter and rate limiter sensor",
    version="0.1.0",
    lifespan=_lifespan,
)

# Apply abuse guard middleware
app.add_middleware(
    RateLimitMiddleware,
    limiter=limiter,
    event_api_url=EVENT_API_URL,
    exempt_paths=["/healthz", "/guard/status"],
    emit_status=_EMIT_STATUS,
    spool_path=_SPOOL_PATH,
)


@app.get("/healthz")
async def healthz():
    """Standalone sensor liveness check with telemetry emission status."""
    return {
        "status": "ok",
        "sensor": "ratelimiter",
        "active_blocks": len(limiter.blocks),
        "active_denylist": len(limiter.denylist),
        "ws_proxying": "enabled",
        "last_emit_status": _EMIT_STATUS["last_emit_status"],
        "last_emit_at": _EMIT_STATUS["last_emit_at"],
        "last_emit_error": _EMIT_STATUS["last_emit_error"],
        "queued_events": len(load_ratelimiter_spool(_SPOOL_PATH)),
    }


@app.get("/guard/status")
async def guard_status():
    return {
        "status": "active",
        "sensor": "ratelimiter",
        "window_seconds": limiter.window_seconds,
        "max_requests": limiter.max_requests,
        "max_body_bytes": MAX_PROXY_BODY_BYTES,
        "active_blocks": len(limiter.blocks),
        "active_denylist": len(limiter.denylist),
        "ws_proxying": "enabled",
        "last_emit_status": _EMIT_STATUS["last_emit_status"],
        "last_emit_at": _EMIT_STATUS["last_emit_at"],
        "last_emit_error": _EMIT_STATUS["last_emit_error"],
        "queued_events": len(load_ratelimiter_spool(_SPOOL_PATH)),
    }


def _upstream_ws_url(path: str = "/stream") -> str:
    base = UPSTREAM_URL.rstrip("/")
    if base.startswith("https://"):
        ws_base = "wss://" + base[len("https://"):]
    elif base.startswith("http://"):
        ws_base = "ws://" + base[len("http://"):]
    else:
        ws_base = f"ws://{base}"
    return f"{ws_base}{path}"


@app.websocket("/stream")
async def proxy_websocket_stream(websocket: WebSocket):
    """Rate-limited bidirectional WebSocket proxy to upstream `/stream`."""
    client_ip = extract_client_ip(websocket, default_host="127.0.0.1")
    decision = limiter.evaluate(client_ip, "/stream")
    if not decision.allowed:
        await websocket.close(code=1008)
        return

    upstream_url = _upstream_ws_url("/stream")
    forward_headers: dict[str, str] = {"x-forwarded-for": client_ip}
    for hdr_name in ("origin", "cookie", "x-api-key", "sec-websocket-protocol"):
        val = websocket.headers.get(hdr_name)
        if val:
            forward_headers[hdr_name] = val

    requested_subprotos = [
        p.strip()
        for p in (websocket.headers.get("sec-websocket-protocol") or "").split(",")
        if p.strip()
    ]

    try:
        async with websockets.connect(
            upstream_url,
            additional_headers=forward_headers,
            subprotocols=requested_subprotos or None,  # type: ignore[arg-type]
            open_timeout=5.0,
        ) as upstream_ws:
            await websocket.accept(subprotocol=getattr(upstream_ws, "subprotocol", None))

            async def _c2u() -> None:
                try:
                    while True:
                        msg = await websocket.receive_text()
                        await upstream_ws.send(msg)
                except WebSocketDisconnect:
                    pass

            async def _u2c() -> None:
                async for msg in upstream_ws:
                    if isinstance(msg, bytes):
                        await websocket.send_bytes(msg)
                    else:
                        await websocket.send_text(str(msg))

            async with anyio.create_task_group() as tg:
                async def _run_c2u() -> None:
                    await _c2u()
                    tg.cancel_scope.cancel()

                async def _run_u2c() -> None:
                    await _u2c()
                    tg.cancel_scope.cancel()

                tg.start_soon(_run_c2u)
                tg.start_soon(_run_u2c)
    except Exception as exc:
        logger.debug(f"WebSocket proxy closed/rejected for {client_ip}: {exc}")
        try:
            await websocket.close(code=1008)
        except Exception:
            pass


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
async def proxy_pass(request: Request, path: str):
    """Transparently forward allowed HTTP requests to upstream target with bounded body buffering."""
    if request.headers.get("upgrade", "").strip().lower() == "websocket":
        return JSONResponse(
            status_code=426,
            content={
                "error": "websocket_proxy_unsupported",
                "message": "WebSocket /stream connections must connect directly to the upstream API service.",
            },
        )

    content_length_raw = request.headers.get("content-length")
    if content_length_raw is not None:
        try:
            declared_len = int(content_length_raw)
        except ValueError:
            return JSONResponse(
                status_code=400,
                content={"error": "invalid_content_length", "message": "Invalid Content-Length header."},
            )
        if declared_len > MAX_PROXY_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={
                    "error": "payload_too_large",
                    "message": f"Request body exceeds {MAX_PROXY_BODY_BYTES} byte limit.",
                },
            )

    normalized_path = path.lstrip("/")
    target_url = f"{UPSTREAM_URL.rstrip('/')}/{normalized_path}"
    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in HOP_BY_HOP_HEADERS
    }

    body_chunks: list[bytes] = []
    total_bytes = 0
    async for chunk in request.stream():
        total_bytes += len(chunk)
        if total_bytes > MAX_PROXY_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={
                    "error": "payload_too_large",
                    "message": f"Request body exceeds {MAX_PROXY_BODY_BYTES} byte limit.",
                },
            )
        body_chunks.append(chunk)
    body = b"".join(body_chunks)

    client = httpx.AsyncClient(timeout=10.0, trust_env=False)
    upstream_resp = None
    try:
        upstream_req = client.build_request(
            method=request.method,
            url=target_url,
            params=request.query_params,
            headers=headers,
            content=body
        )
        upstream_resp = await client.send(upstream_req, stream=True)
        resp_headers = {
            k: v
            for k, v in upstream_resp.headers.items()
            if k.lower() not in HOP_BY_HOP_HEADERS
        }

        async def _close_upstream():
            await upstream_resp.aclose()
            await client.aclose()

        return StreamingResponse(
            upstream_resp.aiter_raw(),
            status_code=upstream_resp.status_code,
            headers=resp_headers,
            background=BackgroundTask(_close_upstream)
        )
    except Exception:
        if upstream_resp is not None:
            await upstream_resp.aclose()
        await client.aclose()
        return JSONResponse(
            status_code=502,
            content={"error": "upstream_connection_error", "message": "Upstream service unreachable."}
        )

