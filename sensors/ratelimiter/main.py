"""
Prohori AI - Standalone API Abuse Guard Service (Reverse Proxy / Edge Filter)
DEFENSIVE LAB COMPONENT.
Intercepts incoming traffic, enforces sliding-window rate limits and escalation,
and emits security events to the Prohori Event API.
"""

import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

from .limiter import SlidingWindowRateLimiter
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

# Configure rate limiter: 10 requests per 10s default
limiter = SlidingWindowRateLimiter(
    window_seconds=int(os.getenv("RATE_LIMIT_WINDOW_SEC", "10")),
    max_requests=int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "10")),
    temp_block_seconds=int(os.getenv("TEMP_BLOCK_SEC", "30")),
    extended_block_seconds=int(os.getenv("EXTENDED_BLOCK_SEC", "180"))
)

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
        "active_blocks": len(limiter.blocks),
        "active_denylist": len(limiter.denylist),
    }


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
async def proxy_pass(request: Request, path: str):
    """Transparently forward allowed requests to upstream target."""
    normalized_path = path.lstrip("/")
    target_url = f"{UPSTREAM_URL.rstrip('/')}/{normalized_path}"
    headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in HOP_BY_HOP_HEADERS
    }

    body = await request.body()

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

