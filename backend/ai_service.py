import os

import httpx


class AIProvider:
    """Small provider interface for OpenAI-compatible chat completion APIs."""

    async def generate(self, prompt: str) -> str | None:
        raise NotImplementedError


class OpenAICompatibleProvider(AIProvider):
    async def generate(self, prompt: str) -> str | None:
        api_key = os.getenv("AI_API_KEY", "").strip()
        if not api_key:
            return None
        base_url = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.getenv("AI_MODEL", "gpt-4o-mini")
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": [{"role": "system", "content": "You are a careful career writing assistant. Never invent facts, metrics, or credentials. Return only the requested content."}, {"role": "user", "content": prompt}], "temperature": 0.4},
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"].strip()


provider = OpenAICompatibleProvider()
