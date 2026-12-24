"""
Prohori AI - Fail-Closed API Key & Signed Session Cookie Authentication
Uses constant-time comparison to prevent timing side-channel attacks.
Fails closed when PROHORI_API_KEY is unset unless DEMO_MODE=true is explicitly set.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import re
import secrets
import time
from urllib.parse import urlparse

from fastapi import Header, HTTPException, Request, WebSocket, status

logger = logging.getLogger("prohori.auth")

SESSION_COOKIE_NAME = "prohori_session"
SESSION_TTL_SECONDS = 8 * 3600
_EPHEMERAL_SESSION_SECRET = secrets.token_bytes(32)

_LOCAL_LAN_ORIGIN_RE = re.compile(
    r"^https?://(localhost|127\.0\.0\.1|192\.168\.\d{1,3}\.\d{1,3}|"
    r"10\.\d{1,3}\.\d{1,3}\.\d{1,3}|172\.(1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(:\d+)?$"
)


def is_demo_mode() -> bool:
    """Return True only when explicit DEMO_MODE=true is configured."""
    return os.getenv("DEMO_MODE", "false").strip().lower() in ("1", "true", "yes")


def is_placeholder_or_weak_key(value: str | None) -> bool:
    """Reject known .env.example placeholders or trivially weak API keys."""
    if value is None:
        return True
    cleaned = value.strip().strip('"').strip("'")
    if len(cleaned) < 8:
        return True
    upper = cleaned.upper()
    if upper.startswith("CHANGE_ME") or (cleaned.startswith("<") and cleaned.endswith(">")):
        return True
    return cleaned.lower() in {"changeme", "secret", "password", "admin", "prohori"}


def get_configured_api_key() -> str | None:
    """Retrieve validated PROHORI_API_KEY from environment (returns None if placeholder/weak)."""
    key = os.getenv("PROHORI_API_KEY")
    if not key or not key.strip():
        return None
    cleaned = key.strip()
    if is_placeholder_or_weak_key(cleaned):
        return None
    return cleaned


def ensure_auth_configured(component: str = "Event API") -> None:
    """Fail closed at startup if no PROHORI_API_KEY is configured outside explicit DEMO_MODE=true."""
    if get_configured_api_key() is None and not is_demo_mode():
        msg = (
            f"SECURITY FAILURE ({component}): PROHORI_API_KEY is not set and DEMO_MODE is not true. "
            "Refusing to boot unauthenticated service. Set PROHORI_API_KEY or set DEMO_MODE=true explicitly."
        )
        logger.critical(msg)
        raise RuntimeError(msg)


def _derive_session_secret() -> bytes:
    configured = get_configured_api_key()
    if configured:
        return hmac.new(
            configured.encode("utf-8"),
            b"prohori-session-signing-v1",
            hashlib.sha256,
        ).digest()
    return _EPHEMERAL_SESSION_SECRET


def create_session_token(
    principal: str = "operator",
    ttl_seconds: int = SESSION_TTL_SECONDS,
) -> str:
    """Issue a compact HMAC-SHA256 authenticated session token."""
    clean_principal = re.sub(r"[^A-Za-z0-9_-]", "", principal)[:32] or "operator"
    exp = int(time.time()) + max(60, ttl_seconds)
    nonce = secrets.token_urlsafe(12)
    payload = f"{clean_principal}.{exp}.{nonce}"
    sig = hmac.new(
        _derive_session_secret(),
        payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}.{sig}"


def verify_session_token(token: str | None) -> str | None:
    """Verify HMAC-SHA256 session token and return authenticated principal, or None."""
    if not token or not isinstance(token, str):
        return None
    parts = token.strip().split(".")
    if len(parts) != 4:
        return None
    principal, exp_str, nonce, sig = parts
    if not principal or not nonce:
        return None
    try:
        exp = int(exp_str)
    except ValueError:
        return None
    if exp < int(time.time()):
        return None

    payload = f"{principal}.{exp_str}.{nonce}"
    expected_sig = hmac.new(
        _derive_session_secret(),
        payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    return principal


def has_valid_api_key(provided: str | None) -> bool:
    """Constant-time check against configured PROHORI_API_KEY (fails closed unless DEMO_MODE=true)."""
    configured_key = get_configured_api_key()
    if not configured_key:
        return is_demo_mode()
    if not provided:
        return False
    return secrets.compare_digest(provided, configured_key)


def is_authenticated_request(request: Request) -> bool:
    """Return True strictly when request presents a verified X-API-Key or signed session cookie."""
    configured_key = get_configured_api_key()
    if not configured_key:
        return False
    x_api_key = request.headers.get("x-api-key")
    if x_api_key and secrets.compare_digest(x_api_key, configured_key):
        return True
    session_cookie = request.cookies.get(SESSION_COOKIE_NAME)
    return verify_session_token(session_cookie) is not None


async def verify_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> str:
    """
    Fail-closed authentication for sensitive read and write endpoints.
    - If PROHORI_API_KEY IS set: accepts matching X-API-Key header OR signed HttpOnly prohori_session cookie.
    - If PROHORI_API_KEY is NOT set: permits ONLY when DEMO_MODE=true; otherwise rejects with 401.
    Returns authenticated operator principal identifier.
    """
    configured_key = get_configured_api_key()
    if not configured_key:
        if is_demo_mode():
            return "demo_operator"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required: server has no PROHORI_API_KEY configured.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    if x_api_key and secrets.compare_digest(x_api_key, configured_key):
        return "api_key_operator"

    session_principal = verify_session_token(request.cookies.get(SESSION_COOKIE_NAME))
    if session_principal:
        return session_principal

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing X-API-Key header or session cookie. Access denied.",
        headers={"WWW-Authenticate": "ApiKey"},
    )


def _is_trusted_ws_origin(origin: str) -> bool:
    """Validate browser WebSocket Origin against explicit CORS_ORIGINS or local dev LAN rules."""
    cleaned = origin.strip().rstrip("/")
    if not cleaned:
        return False
    raw_cors = os.getenv("CORS_ORIGINS", "")
    if raw_cors:
        # Support JSON list or comma-separated origins in env
        candidates = [
            c.strip().strip('"').strip("'").rstrip("/")
            for c in raw_cors.strip("[]").split(",")
            if c.strip()
        ]
        if cleaned in candidates:
            return True
    parsed = urlparse(cleaned)
    if parsed.scheme in ("http", "https") and parsed.netloc and _LOCAL_LAN_ORIGIN_RE.match(cleaned):
        return True
    return False


def verify_ws_api_key(websocket: WebSocket) -> bool:
    """
    Validate WebSocket Origin (when present) and X-API-Key header or signed HttpOnly session cookie.
    Query-string tokens (?api_key=, ?token=) are rejected so secrets never leak into logs.
    """
    origin = websocket.headers.get("origin")
    if origin and not _is_trusted_ws_origin(origin):
        logger.warning(f"Rejected WebSocket connection from untrusted origin: {origin}")
        return False

    configured_key = get_configured_api_key()
    if not configured_key:
        return is_demo_mode()

    header_key = websocket.headers.get("x-api-key")
    if header_key and secrets.compare_digest(header_key, configured_key):
        return True

    cookie_token = websocket.cookies.get(SESSION_COOKIE_NAME)
    if verify_session_token(cookie_token) is not None:
        return True

    return False
