import json
import os
from typing import AsyncGenerator
import httpx
from .base import BaseLLMProvider

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

class GeminiProvider(BaseLLMProvider):

    def __init__(self, model_name: str, system_prompts: dict):
        super().__init__(model_name, system_prompts)
        self._api_key = os.getenv("GEMINI_API_KEY")
        if not self._api_key:
            raise ValueError("GEMINI_API_KEY saknas i .env filen")

    async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
    ) -> AsyncGenerator[str, None]:
        system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)
        payload = self._build_payload(system_prompt, text)
        url = f"{GEMINI_BASE_URL}/models/{self.model_name}:streamGenerateContent?alt=sse"
        headers = {
            "x-goog-api-key": self._api_key,
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", url, json=payload, headers=headers) as response:
                try:
                    response.raise_for_status()
                except httpx.HTTPStatusError as e:
                    raise httpx.HTTPStatusError(
                        f"Gemini API error: {e.response.status_code}",
                        request=e.request,
                        response=e.response,
                    ) from None
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    json_str = line[6:].strip()
                    if not json_str:
                        continue
                    try:
                        data = json.loads(json_str)
                        content = (
                            data.get("candidates", [{}])[0]
                            .get("content", {})
                            .get("parts", [{}])[0]
                            .get("text", "")
                        )
                        if content:
                            yield f"data: {json.dumps({'token': content})}\n\n"
                    except (json.JSONDecodeError, IndexError):
                        continue

        yield f"data: {json.dumps({'done': True})}\n\n"

    def _build_payload(self, system_prompt: str, text: str) -> dict:
        return {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": text}]}],
        }