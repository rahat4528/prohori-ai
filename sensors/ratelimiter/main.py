"""
Prohori AI - Standalone API Abuse Guard Service (Reverse Proxy / Edge Filter)
DEFENSIVE LAB COMPONENT.
Intercepts incoming traffic, enforces sliding-window rate limits and escalation,
emits security events to the Prohori Event API, and enforces bounded request body sizes.

Note on WebSockets: Standalone HTTP proxy does not terminate WebSocket upgrades; connect
real-time `/stream` clients directly to the upstream API service.
"""

import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

from .limiter import build_configured_limiter
from .middleware import RateLimitMiddleware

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

app = FastAPI(
    title="Prohori API Abuse Guard Service",
    description="Protective defensive edge filter and rate limiter sensor",
    version="0.1.0"
)

UPSTREAM_URL = os.getenv("UPSTREAM_URL", "http://api:8000")
EVENT_API_URL = os.getenv("EVENT_API_URL", "http://api:8000")
MAX_PROXY_BODY_BYTES = int(os.getenv("MAX_PROXY_BODY_BYTES", str(1024 * 1024)))

# Unified limiter factory shared with API default_limiter
limiter = build_configured_limiter(default_max_requests=60)

# Apply abuse guard middleware
app.add_middleware(
    RateLimitMiddleware,
    limiter=limiter,
    event_api_url=EVENT_API_URL,
    exempt_paths=["/healthz", "/guard/status"]
)


@app.get("/healthz")
async def healthz():
    """Standalone sensor liveness check (independent of upstream availability)."""
    return {
        "status": "ok",
        "sensor": "ratelimiter",
        "active_blocks": len(limiter.blocks),
        "active_denylist": len(limiter.denylist),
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
        "ws_proxying": "not_supported_use_upstream_stream_directly",
    }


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

    client = httpx.AsyncClient(timeout=10.0)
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

