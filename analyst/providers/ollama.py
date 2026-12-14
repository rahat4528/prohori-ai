"""
Local Ollama LLM Provider (Data-Sovereignty & Offline Mode)
Telemetry never leaves the local machine.
"""

import logging
import os
import time

import httpx

from .base import LLMProvider

logger = logging.getLogger("prohori.llm.ollama")


class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2", timeout: float = 180.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout
        self._unreachable_until: float = 0.0

    @property
    def provider_name(self) -> str:
        return f"ollama-local ({self.model})"

    async def generate(self, prompt: str, system_prompt: str = "", format: str | None = None) -> str:
        now = time.monotonic()
        if now < self._unreachable_until:
            raise ConnectionError("Ollama circuit breaker open (server recently unreachable).")

        url = f"{self.base_url}/api/generate"
        num_predict = int(os.getenv("OLLAMA_NUM_PREDICT", "1000"))
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "keep_alive": "60m",
            "options": {
                "temperature": 0.2,
                "num_predict": num_predict
            }
        }
        if format == "json" or "json" in system_prompt.lower() or "json" in prompt.lower():
            payload["format"] = "json"

        timeout_cfg = httpx.Timeout(self.timeout, connect=1.0)
        try:
            # Local Ollama must never transit HTTP_PROXY / HTTPS_PROXY env vars
            async with httpx.AsyncClient(timeout=timeout_cfg, trust_env=False) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code != 200:
                    raise RuntimeError(f"Ollama returned {resp.status_code}: {resp.text}")
                data = resp.json()
                self._unreachable_until = 0.0
                return data.get("response", "")
        except (httpx.HTTPError, OSError) as exc:
            self._unreachable_until = time.monotonic() + 30.0
            raise ConnectionError(f"Ollama unreachable at {self.base_url}: {exc}") from exc

