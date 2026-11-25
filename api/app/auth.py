"""
Prohori AI - Opt-in API Key Authentication
Uses constant-time comparison to prevent timing side-channel attacks.
"""
import logging
import os
import secrets

from fastapi import Header, HTTPException, WebSocket, status

logger = logging.getLogger("prohori.auth")


def get_configured_api_key() -> str | None:
    """Retrieve PROHORI_API_KEY from environment."""
    key = os.getenv("PROHORI_API_KEY")
    return key.strip() if key and key.strip() else None


def has_valid_api_key(provided: str | None) -> bool:
    """Constant-time check against configured PROHORI_API_KEY (True when auth disabled)."""
    configured_key = get_configured_api_key()
    if not configured_key:
        return True
    if not provided:
        return False
    return secrets.compare_digest(provided, configured_key)


async def verify_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key")
) -> None:
    """
    Opt-in API-key authentication for sensitive endpoints.
    - If PROHORI_API_KEY is NOT set: auth is disabled (local demo mode).
    - If PROHORI_API_KEY IS set: incoming request MUST supply matching X-API-Key.
    Uses secrets.compare_digest to eliminate timing attack vectors.
    """
    if not has_valid_api_key(x_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header. Access denied.",
            headers={"WWW-Authenticate": "ApiKey"}
        )


def verify_ws_api_key(websocket: WebSocket) -> bool:
    """Validate optional X-API-Key header or query token on WebSocket handshakes."""
    configured_key = get_configured_api_key()
    if not configured_key:
        return True
    candidate = (
        websocket.headers.get("x-api-key")
        or websocket.query_params.get("api_key")
        or websocket.query_params.get("token")
    )
    return has_valid_api_key(candidate)
