from abc import ABC, abstractmethod
from typing import AsyncGenerator


class BaseLLMProvider(ABC):
    """
    Abstrakt basklass för LLM-providers.
    Implementera denna för att lägga till en ny provider (Ollama, OpenAI, etc.)
    """

    def __init__(self, model_name: str, system_prompts: dict[str, str]):
        self.model_name = model_name
        self.system_prompts = system_prompts

    @abstractmethod
    async def stream_response(
        self,
        text: str,
        context: list[str],
        feedback_type: str,
    ) -> AsyncGenerator[str, None]:
        """
        Strömmar tokens som Server-Sent Events (SSE).
        Varje yield ska vara en sträng på formatet:
            'data: {"token": "..."}\n\n'  (löpande token)
            'data: {"done": true}\n\n'    (avslutning)
        """
        ...

    # ── Helpers som delas av alla providers ──────────────────────────────────

    def _build_system_prompt(self, base_prompt: str, context: str) -> str:
        return f"""{base_prompt}

Använd följande som kontext när du besvarar frågan.
Om svaret inte finns i kontexten ska du inte gissa.

Kontext:
{context}"""

    def _resolve_system_prompt(self, context: list[str], feedback_type: str) -> str:
        base = self.system_prompts.get(feedback_type, "")
        rag_context = "\n\n".join(context)
        return self._build_system_prompt(base, rag_context)