
from .base import BaseLLMProvider
from google import genai
import os
from typing import AsyncGenerator
import json


#API REFERENCE
#https://ai.google.dev/api/generate-content#method:-models.streamgeneratecontent


class GeminiProvider(BaseLLMProvider):
    def __init__(self, model_name: str, system_prompts: dict):
        super().__init__(model_name, system_prompts)
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY saknas i .env filen")
        self._client = genai.Client(api_key=api_key)

    async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
    ) -> AsyncGenerator[str, None]:
            system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)


            response = await self._client.aio.models.generate_content_stream(
                model=self.model_name,
                contents=text,
                config={"system_instruction": system_prompt},
            )

            async for chunk in response:
                try:
                    content = chunk.text  # None om inget text-chunk
                    
                    if content:
                        yield f"data: {json.dumps({'token': content})}\n\n"
                except Exception:
                    continue

            yield f"data: {json.dumps({'done': True})}\n\n"