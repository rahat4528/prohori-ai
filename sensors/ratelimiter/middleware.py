"""
FastAPI / Starlette Middleware for API Abuse Guard.
Emits security events to the Prohori Event API whenever a client is rate-limited or blocked.
"""

import asyncio
import logging
import os
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from sensors.ip_utils import extract_client_ip

from .limiter import LimiterDecision, SlidingWindowRateLimiter

logger = logging.getLogger("prohori.ratelimiter")


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        limiter: SlidingWindowRateLimiter | None = None,
        event_api_url: str = "http://localhost:8000",
        event_callback: Callable[[dict], Any] | None = None,
        exempt_paths: list[str] | None = None
    ):
        super().__init__(app)
        self.limiter = limiter or SlidingWindowRateLimiter()
        self.event_api_url = event_api_url
        self.event_callback = event_callback
        self.exempt_paths = exempt_paths or ["/healthz", "/docs", "/openapi.json", "/stream"]
        self.exempt_paths_set = {p.rstrip("/") or "/" for p in self.exempt_paths}
        self._bg_tasks: set[asyncio.Task[Any]] = set()

    def get_client_ip(self, request: Request) -> str:
        return extract_client_ip(request, default_host="127.0.0.1")

    async def emit_block_event(self, ip: str, path: str, decision: LimiterDecision):
        """Send blocked_request event to Event API."""
        severity = "high" if decision.escalation in ("extended_block", "denylist") else "medium"
        event_payload = {
            "source": "ratelimiter",
            "severity": severity,
            "type": "blocked_request",
            "details": {
                "source_ip": ip,
                "path": path,
                "window": decision.window,
                "count": decision.count,
                "limit": decision.limit,
                "escalation": decision.escalation,
                "retry_after": decision.retry_after,
                "ts": datetime.now(UTC).isoformat()
            }
        }

        # If a direct callback is registered (e.g. running inside same process), call it
        if self.event_callback:
            try:
                if asyncio.iscoroutinefunction(self.event_callback):
                    await self.event_callback(event_payload)
                else:
                    self.event_callback(event_payload)
                return
            except Exception as e:
                logger.warning(f"Error executing internal event callback: {e}")

        # Otherwise send via HTTP to Event API
        headers = {"Content-Type": "application/json"}
        api_key = (os.getenv("PROHORI_API_KEY") or "").strip()
        if api_key:
            headers["X-API-Key"] = api_key
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                await client.post(
                    f"{self.event_api_url}/events",
                    json=event_payload,
                    headers=headers,
                )
                logger.info(f"Emitted ratelimiter event for {ip} -> {decision.escalation}")
        except Exception as e:
            logger.warning(f"Could not forward ratelimiter event to {self.event_api_url}: {e}")

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path
        normalized_path = path.rstrip("/") or "/"

        # Exact-path exemption matching (prevents '/healthz-anything' prefix bypass)
        if normalized_path in self.exempt_paths_set:
            return await call_next(request)

        client_ip = self.get_client_ip(request)
        decision = self.limiter.evaluate(client_ip, path)

        if not decision.allowed:
            # Emit telemetry while keeping task reference until completion
            task = asyncio.create_task(self.emit_block_event(client_ip, path, decision))
            self._bg_tasks.add(task)
            task.add_done_callback(self._bg_tasks.discard)

            headers = {
                "Retry-After": str(decision.retry_after),
                "X-RateLimit-Limit": str(decision.limit),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Escalation": decision.escalation
            }

            return JSONResponse(
                status_code=decision.status_code,
                content={
                    "error": "rate_limit_exceeded",
                    "message": decision.message,
                    "retry_after_seconds": decision.retry_after,
                    "escalation": decision.escalation
                },
                headers=headers
            )

        # Allowed request
        response = await call_next(request)
        remaining = max(0, decision.limit - decision.count)
        response.headers["X-RateLimit-Limit"] = str(decision.limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Escalation"] = decision.escalation
        return response

