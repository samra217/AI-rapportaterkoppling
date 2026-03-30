
from .base import BaseLLMProvider
from openai import AsyncOpenAI
import os
from typing import AsyncGenerator
import json


class OpenAIProvider(BaseLLMProvider):

    async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
    ) -> AsyncGenerator[str, None]:
        

        client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)


        response = await client.responses.create(
            model=self.model_name,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            stream=True,
        )

        async for event in response:
            try:
               
                if event.type == "response.output_text.delta":
                    content = event.delta
                    if content:
                        yield f"data: {json.dumps({'token': content})}\n\n"

                
                elif event.type == "response.completed":
                    yield f"data: {json.dumps({'done': True})}\n\n"
                    break

            except Exception:
                continue

