"""
Prohori AI - PII & Secret Redaction Engine
MANDATORY PRE-PROCESSING STEP BEFORE ANY LLM INVOCATION.
Scrubs passwords, API keys, bearer tokens, JWTs, emails, and credentials
from event details and free-text queries so sensitive operational data never reaches models.
"""

import copy
import re
from typing import Any

# Regex patterns for sensitive data
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
JWT_REGEX = re.compile(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+")
BEARER_REGEX = re.compile(r"Bearer\s+[A-Za-z0-9_\-\.=]+", re.IGNORECASE)
API_KEY_REGEX = re.compile(
    r"(?:api[_-]?key|secret|client[_-]?secret|access[_-]?token|refresh[_-]?token|token|password|passwd|pwd)\s*[:=]\s*['\"]?([A-Za-z0-9_\-\.@!$%^&*]{6,})['\"]?",
    re.IGNORECASE,
)
GENERIC_SECRET_REGEX = re.compile(
    r"\b(?:ghp_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{20,}|AKIA[0-9A-Z]{16}|sk-ant-[a-zA-Z0-9_-]{20,}|sk-[a-zA-Z0-9]{20,}|gsk_[a-zA-Z0-9]{20,}|AIza[0-9A-Za-z\-_]{35})\b"
)
PEM_PRIVATE_KEY_REGEX = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.IGNORECASE,
)
CARD_REGEX = re.compile(r"\b(?:\d{4}[-\s]){3}\d{4}\b")
PHONE_REGEX = re.compile(r"(?<!\w)\+\d{1,3}[-\s]?\d{8,12}\b")
COOKIE_KV_REGEX = re.compile(r"(?:cookie|session|otp)\s*[:=]\s*['\"]?([A-Za-z0-9_\-\.=]{4,})['\"]?", re.IGNORECASE)

# Sensitive dictionary keys to immediately redact values of
SENSITIVE_KEYS = {
    "password", "passwd", "pwd", "password_tried", "secret", "api_key",
    "token", "access_token", "refresh_token", "private_key", "privkey",
    "authorization", "client_secret", "api_secret", "cookie", "otp"
}


def redact_string(text: str) -> str:
    """Scrub sensitive patterns from a raw string."""
    if not isinstance(text, str):
        return text

    # Redact PEM private keys
    text = PEM_PRIVATE_KEY_REGEX.sub("[REDACTED_PRIVATE_KEY]", text)
    # Redact JWTs
    text = JWT_REGEX.sub("[REDACTED_JWT_TOKEN]", text)
    # Redact Bearer tokens
    text = BEARER_REGEX.sub("Bearer [REDACTED_TOKEN]", text)
    # Redact explicit key=value / secret=value assignments
    text = API_KEY_REGEX.sub(lambda m: m.group(0).replace(m.group(1), "[REDACTED_CREDENTIAL]"), text)
    text = COOKIE_KV_REGEX.sub(lambda m: m.group(0).replace(m.group(1), "[REDACTED_CREDENTIAL]"), text)
    # Redact provider/platform API keys (GitHub, AWS, OpenAI, Anthropic, Groq, Gemini)
    text = GENERIC_SECRET_REGEX.sub("[REDACTED_API_SECRET]", text)
    # Redact formatted payment cards and international phone numbers
    text = CARD_REGEX.sub("[REDACTED_CARD]", text)
    text = PHONE_REGEX.sub("[REDACTED_PHONE]", text)
    # Redact emails
    text = EMAIL_REGEX.sub("[REDACTED_EMAIL]", text)
    return text


# Non-secret password metadata emitted by the deception honeypot (never contains plaintext)
PASSWORD_METADATA_ALLOWLIST = {
    "password_length",
    "password_classes",
    "password_is_common",
    "password_fingerprint",
}


def redact_data(data: dict | list | str | Any) -> Any:
    """Recursively scrub sensitive keys and regex patterns from any Python data structure."""
    if isinstance(data, dict):
        scrubbed = {}
        for k, v in data.items():
            k_lower = str(k).lower()
            if k_lower in PASSWORD_METADATA_ALLOWLIST:
                scrubbed[k] = v
            elif any(sensitive in k_lower for sensitive in SENSITIVE_KEYS):
                scrubbed[k] = "[REDACTED_CREDENTIAL]"
            else:
                scrubbed[k] = redact_data(v)
        return scrubbed
    elif isinstance(data, list):
        return [redact_data(item) for item in data]
    elif isinstance(data, str):
        return redact_string(data)
    else:
        return data


def sanitize_for_analyst(event_dict: dict[str, Any]) -> dict[str, Any]:
    """Prepares a deep-copied, scrubbed copy of an event for LLM analysis."""
    clean_copy = copy.deepcopy(event_dict)
    if "details" in clean_copy and isinstance(clean_copy["details"], dict):
        clean_copy["details"] = redact_data(clean_copy["details"])
    return clean_copy

