import json
from typing import AsyncGenerator

import httpx

from .base import BaseLLMProvider

OLLAMA_BASE_URL = "http://localhost:11434"


class OllamaProvider(BaseLLMProvider):
    """
    LLM-provider för lokal Ollama-instans.
    Kommunicerar med /api/chat och strömmar SSE-tokens till frontend.
    """

    async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
    ) -> AsyncGenerator[str, None]:
        system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)
        payload = self._build_payload(system_prompt, text)

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{OLLAMA_BASE_URL}/api/chat",
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.strip():
                        continue
                    try:
                        data = json.loads(line)
                        if "message" in data:
                            content = data["message"].get("content", "")
                            if content:
                                yield f"data: {json.dumps({'token': content})}\n\n"
                        if data.get("done", False):
                            yield f"data: {json.dumps({'done': True})}\n\n"
                            break
                    except json.JSONDecodeError:
                        continue

    def _build_payload(self, system_prompt: str, text: str) -> dict:
        return {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            "stream": True,
        }