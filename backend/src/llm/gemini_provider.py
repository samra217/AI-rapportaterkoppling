import os
import asyncio
from typing import AsyncGenerator
import json
from google import genai
from google.genai import types
from .base import BaseLLMProvider
from google.genai.errors import ServerError
from typing import Any
from ..message_models import AnalyzeResponse

class GeminiProvider(BaseLLMProvider):

    def __init__(self, model_name: str, system_prompts: dict):
        super().__init__(model_name, system_prompts)
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY saknas i .env filen")
        self._client = genai.Client(api_key=api_key)
        self._sessions: dict[str, any] = {}  # session_id -> Chat-objekt

    def _get_or_create_session(self, session_id: str, system_prompt: str, feedback_type: str, mime: str = None, schema: dict = None):
        current = self._sessions.get(session_id)

        # Återanvänd om samma feedback_type
        if current and current["feedback_type"] == feedback_type and current["schema"] == schema:
            return current["chat"]

        # Annars skapa ny chat — med befintlig historik om sessionen redan finns
        history = current["chat"].get_history() if current else None

        config_kwargs = {"system_instruction": system_prompt}
        if mime:
            config_kwargs["response_mime_type"] = mime
        if schema:
            config_kwargs["response_schema"] = schema


        new_chat = self._client.chats.create(
            model=self.model_name,
            config=types.GenerateContentConfig(**config_kwargs),
            history=history,
        )
        self._sessions[session_id] = {"chat": new_chat, "feedback_type": feedback_type, "schema" : schema}
        return new_chat

    def clear_session(self, session_id: str) -> None:
        keys_to_remove = [k for k in self._sessions if k.startswith(f"{session_id}:")]
        for key in keys_to_remove:
            self._sessions.pop(key)
    async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
        session_id: str = "default",
    ) -> AsyncGenerator[str, None]:
        system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)
        chat = self._get_or_create_session(session_id, system_prompt, feedback_type)
        max_retries = 3

        for attempt in range(max_retries):
            try:
                queue = asyncio.Queue()
                loop = asyncio.get_running_loop()

                def producer():
                    try:
                        for chunk in chat.send_message_stream(text):
                            if chunk.text:
                                loop.call_soon_threadsafe(queue.put_nowait, chunk.text)
                    except Exception as e:
                        loop.call_soon_threadsafe(queue.put_nowait, e)
                    finally:
                        loop.call_soon_threadsafe(queue.put_nowait, None)

                loop.run_in_executor(None, producer)

                while True:
                    token = await queue.get()
                    if token is None:
                        break
                    if isinstance(token, Exception):
                        raise token
                    yield f"data: {json.dumps({'token': token})}\n\n"

                yield f"data: {json.dumps({'done': True})}\n\n"
                return

            except ServerError as e:
                if "503" in str(e) and attempt < max_retries - 1:
                    yield f"data: {json.dumps({'type': 'status', 'message': f'API error, retrying... ({attempt + 1}/{max_retries})'})}\n\n"
                    await asyncio.sleep(2 ** attempt)
                else:
                    yield f"data: {json.dumps({'type': 'error', 'message': 'Gemini API is unavailable'})}\n\n"
                    raise

    
    async def generate_structured(
        self, 
        text: str,
        context: list[str],
        feedback_type: str,
        schema: dict,
        session_id: str = "default") -> AnalyzeResponse:
        system_prompt = self.prompt_builder.get_system_prompt(feedback_type, context)
        chat = self._get_or_create_session(session_id, system_prompt, feedback_type, mime="application/json", schema=schema)
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = await asyncio.get_running_loop().run_in_executor(
                    None, lambda: chat.send_message(text)
                )
                try:
                    return json.loads(response.text)
                except json.JSONDecodeError as e:
                    raise ValueError("Kunde inte parse:a JSON-svar {e}")
            except ServerError as e:
                if "503" in str(e) and attempt < max_retries -1:
                    await asyncio.sleep(2**attempt)
                else:
                    raise
        
        