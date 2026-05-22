from abc import ABC, abstractmethod
from typing import AsyncGenerator
from models.prompt_model import PromptBuilder


class BaseLLMProvider(ABC):
    """
    Abstrakt basklass för LLM-providers.
    Implementera denna för att lägga till en ny provider (Ollama, OpenAI, etc.)
    """

    def __init__(self, model_name: str, system_prompts: dict[str, str]):
        self.model_name = model_name
        self.prompt_builder = PromptBuilder(system_prompts)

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

    
    async def generate_structured(
        self, 
        text: str,
        context: list[str],
        feedback_type: str,
        schema: dict,
        session_id: str = "default") -> dict[any]:
        raise NotImplementedError