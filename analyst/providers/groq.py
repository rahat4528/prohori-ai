"""
Groq Cloud LLM Provider (Free Tier OpenAI-compatible endpoint)
"""

import logging

import httpx

from .base import LLMProvider

logger = logging.getLogger("prohori.llm.groq")


class GroqProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        self.api_key = api_key
        self.model = model
        self.endpoint = "https://api.groq.com/openai/v1/chat/completions"

    @property
    def provider_name(self) -> str:
        return f"groq ({self.model})"

    async def generate(self, prompt: str, system_prompt: str = "", format: str | None = None) -> str:
        from analyst.providers import is_cloud_egress_blocked

        if is_cloud_egress_blocked():
            raise PermissionError("External Groq API egress blocked by local data-sovereignty policy.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 1024
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(self.endpoint, headers=headers, json=payload)
                if resp.status_code != 200:
                    raise RuntimeError(f"Groq API returned {resp.status_code}: {resp.text}")
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except httpx.HTTPError as exc:
            raise ConnectionError(f"Groq API request error: {exc}") from exc

