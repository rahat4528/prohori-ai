"""
Prohori AI - LLM Provider Factory & Sovereignty Egress Gate

Sovereignty semantics for `LLM_PROVIDER`:
- Default policy is local-first (`local_mode=True`, `cloud_egress_blocked=True`) unless
  `LLM_PROVIDER` is explicitly `"gemini"` / `"groq"`, or `SOVEREIGNTY_MODE=cloud`,
  or persisted operator state restores `"cloud"`.
- Under `LLM_PROVIDER=auto`, local mode resolves `DeterministicOfflineProvider` (or
  Ollama if `LOCAL_LLM_BACKEND=ollama`); once cloud egress is enabled via `/sovereignty/toggle`,
  `auto` resolves `Gemini -> Groq -> Ollama -> DeterministicOfflineProvider`.
"""

import logging
import os
from typing import Any

from .base import LLMProvider
from .gemini import GeminiProvider
from .groq import GroqProvider
from .offline import DeterministicOfflineProvider
from .ollama import OllamaProvider

logger = logging.getLogger("prohori.llm.factory")


def _initial_is_local() -> bool:
    explicit_mode = os.getenv("SOVEREIGNTY_MODE", "").strip().lower()
    if explicit_mode == "cloud":
        return False
    if explicit_mode == "local":
        return True
    return os.getenv("LLM_PROVIDER", "offline").lower() not in ("gemini", "groq")


# Canonical shared sovereignty state enforced across all LLM providers & API routes
SOVEREIGNTY_STATE: dict[str, bool] = {
    "local_mode": _initial_is_local(),
    "cloud_egress_blocked": _initial_is_local(),
    "pii_redaction_enforced": True,
}

_PROVIDER_CONSUMERS: list[Any] = []


def register_provider_consumer(consumer: Any) -> None:
    """Register an agent or assistant singleton whose provider refreshes on sovereignty toggle."""
    if consumer not in _PROVIDER_CONSUMERS:
        _PROVIDER_CONSUMERS.append(consumer)


def refresh_all_providers() -> None:
    """Reload providers across all registered agent/assistant singletons."""
    for consumer in _PROVIDER_CONSUMERS:
        refresh_fn = getattr(consumer, "refresh_provider", None)
        if callable(refresh_fn):
            refresh_fn()


def is_cloud_egress_blocked() -> bool:
    """Return True whenever local data-sovereignty policy blocks external LLM egress."""
    return bool(SOVEREIGNTY_STATE.get("cloud_egress_blocked", True))


def set_sovereignty_mode(mode: str) -> dict[str, bool]:
    """Update shared sovereignty egress policy and environment provider setting."""
    normalized = mode.strip().lower()
    if normalized == "local":
        SOVEREIGNTY_STATE["local_mode"] = True
        SOVEREIGNTY_STATE["cloud_egress_blocked"] = True
        local_backend = os.getenv("LOCAL_LLM_BACKEND", "").strip().lower()
        os.environ["LLM_PROVIDER"] = local_backend if local_backend in ("ollama", "offline") else "offline"
    elif normalized == "cloud":
        SOVEREIGNTY_STATE["local_mode"] = False
        SOVEREIGNTY_STATE["cloud_egress_blocked"] = False
        os.environ["LLM_PROVIDER"] = "auto"
    else:
        raise ValueError(f"Unsupported sovereignty mode: {mode}")
    return dict(SOVEREIGNTY_STATE)


def get_llm_provider() -> LLMProvider:
    """Instantiate configured LLM provider according to sovereignty policy and environment."""
    choice = os.getenv("LLM_PROVIDER", "auto").lower()

    if choice == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = os.getenv("OLLAMA_MODEL", "llama3.2")
        timeout = float(os.getenv("OLLAMA_TIMEOUT", "120.0"))
        return OllamaProvider(base_url=base_url, model=model, timeout=timeout)

    if choice == "offline":
        return DeterministicOfflineProvider()

    # Cloud LLM backends are permitted ONLY when cloud_egress_blocked is False
    if not is_cloud_egress_blocked():
        if choice == "gemini" or (choice == "auto" and os.getenv("GEMINI_API_KEY")):
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
                return GeminiProvider(api_key=api_key, model=model)

        if choice == "groq" or (choice == "auto" and os.getenv("GROQ_API_KEY")):
            api_key = os.getenv("GROQ_API_KEY")
            if api_key:
                model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
                return GroqProvider(api_key=api_key, model=model)

    # Default fallback to deterministic offline RAG engine
    if choice not in ("auto", "offline", "ollama", "gemini", "groq"):
        logger.warning(f"Unknown LLM_PROVIDER='{choice}'; falling back to DeterministicOfflineProvider.")
    return DeterministicOfflineProvider()


__all__ = [
    "DeterministicOfflineProvider",
    "GeminiProvider",
    "GroqProvider",
    "LLMProvider",
    "OllamaProvider",
    "SOVEREIGNTY_STATE",
    "get_llm_provider",
    "is_cloud_egress_blocked",
    "refresh_all_providers",
    "register_provider_consumer",
    "set_sovereignty_mode",
]

