"""
Prohori AI - Session Authentication Routes
Issues HMAC-SHA256 signed HttpOnly cookies so browser operators never embed API secrets in JS.
"""

from __future__ import annotations

import secrets

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from sensors.ip_utils import extract_client_ip, is_trusted_https_request
from sensors.ratelimiter.limiter import SlidingWindowRateLimiter

from ..auth import (
    SESSION_COOKIE_NAME,
    SESSION_TTL_SECONDS,
    create_session_token,
    get_configured_api_key,
    is_demo_mode,
    verify_session_token,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

_login_limiter = SlidingWindowRateLimiter(
    window_seconds=60,
    max_requests=10,
    temp_block_seconds=60,
    extended_block_seconds=300,
)


class LoginRequest(BaseModel):
    api_key: str = Field(..., min_length=1, max_length=256, description="Operator API key passphrase")


@router.get("/session", summary="Inspect current operator authentication session state")
async def get_auth_session(request: Request) -> dict[str, bool | str | None]:
    """Return non-sensitive session status so the browser knows whether login is required."""
    configured = get_configured_api_key()
    demo = is_demo_mode()

    if not configured:
        return {
            "authenticated": demo,
            "auth_required": not demo,
            "demo_mode": demo,
            "operator_id": "demo_operator" if demo else None,
        }

    header_key = request.headers.get("x-api-key")
    if header_key and secrets.compare_digest(header_key, configured):
        return {
            "authenticated": True,
            "auth_required": True,
            "demo_mode": demo,
            "operator_id": "api_key_operator",
        }

    principal = verify_session_token(request.cookies.get(SESSION_COOKIE_NAME))
    return {
        "authenticated": principal is not None,
        "auth_required": True,
        "demo_mode": demo,
        "operator_id": principal,
    }


@router.post("/login", summary="Sign in with operator API key to receive HttpOnly session cookie")
async def login(payload: LoginRequest, request: Request, response: Response) -> dict[str, bool | str]:
    """Validate API key with brute-force protection and issue signed HttpOnly session cookie."""
    client_ip = extract_client_ip(request, default_host="127.0.0.1")
    decision = _login_limiter.evaluate(client_ip, "/auth/login")
    if not decision.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many authentication attempts. Retry after {decision.retry_after}s.",
            headers={"Retry-After": str(decision.retry_after)},
        )

    configured = get_configured_api_key()
    if not configured:
        if is_demo_mode():
            return {
                "authenticated": True,
                "auth_required": False,
                "demo_mode": True,
                "operator_id": "demo_operator",
            }
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server authentication is not configured (missing PROHORI_API_KEY).",
        )

    if not secrets.compare_digest(payload.api_key.strip(), configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid operator API key.",
        )

    token = create_session_token(principal="session_operator", ttl_seconds=SESSION_TTL_SECONDS)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        path="/",
        secure=is_trusted_https_request(request),
    )
    return {
        "authenticated": True,
        "auth_required": True,
        "demo_mode": False,
        "operator_id": "session_operator",
    }


@router.post("/logout", summary="Clear operator authentication session cookie")
async def logout(response: Response) -> dict[str, bool]:
    """Revoke session cookie and instruct browser to clear site auth state."""
    response.delete_cookie(key=SESSION_COOKIE_NAME, path="/")
    response.headers["Clear-Site-Data"] = '"cookies", "storage"'
    return {"authenticated": False}
