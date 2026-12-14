"""
Google Gemini LLM Provider (Free Tier REST integration)
"""

import logging

import httpx

from .base import LLMProvider

logger = logging.getLogger("prohori.llm.gemini")


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash"):
        self.api_key = api_key
        self.model = model
        self.endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    @property
    def provider_name(self) -> str:
        return f"gemini ({self.model})"

    async def generate(self, prompt: str, system_prompt: str = "", format: str | None = None) -> str:
        from analyst.providers import is_cloud_egress_blocked

        if is_cloud_egress_blocked():
            raise PermissionError("External Gemini API egress blocked by local data-sovereignty policy.")

        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }

        contents = []
        if system_prompt:
            contents.append({"role": "user", "parts": [{"text": f"System Guidelines:\n{system_prompt}"}]})
            contents.append({"role": "model", "parts": [{"text": "Understood. I will strictly follow these security analyst instructions."}]})

        contents.append({"role": "user", "parts": [{"text": prompt}]})

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 1024
            }
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(self.endpoint, json=payload, headers=headers)
                if resp.status_code != 200:
                    raise RuntimeError(f"Gemini API returned {resp.status_code}: {resp.text}")
                data = resp.json()
                candidates = data.get("candidates", [])
                if not candidates:
                    return "No analysis candidate generated."
                return candidates[0]["content"]["parts"][0]["text"]
        except httpx.HTTPError as exc:
            raise ConnectionError(f"Gemini API request error: {exc}") from exc

