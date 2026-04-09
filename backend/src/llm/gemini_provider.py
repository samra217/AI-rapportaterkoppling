
from .base import BaseLLMProvider
from google import genai
import os
from typing import AsyncGenerator
import json


#API REFERENCE
#https://ai.google.dev/api/generate-content#method:-models.streamgeneratecontent


class GeminiProvider(BaseLLMProvider):


        async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
    ) -> AsyncGenerator[str, None]:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                raise ValueError("GEMINI_API_KEY saknas i .env filen")
        
            client = genai.Client(api_key=api_key)
            system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)


            response = await client.aio.models.generate_content_stream(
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