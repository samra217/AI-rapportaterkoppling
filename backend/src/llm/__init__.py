from .base import BaseLLMProvider
from .ollama_provider import OllamaProvider



def create_provider(
    provider: str,
    model_name: str,
    system_prompts: dict[str, str],
    **kwargs,
) -> BaseLLMProvider:
    """
    Factory-funktion för att skapa en LLM-provider.

    Användning:
        llm = create_provider("ollama", "llama3", system_prompts)
        llm = create_provider("openai", "gpt-4o", system_prompts, api_key="sk-...")
    """
    providers = {
        "ollama": OllamaProvider,
        #"openai": OpenAIProvider
    }
    cls = providers.get(provider)
    if cls is None:
        raise ValueError(f"Okänd provider '{provider}'. Tillgängliga: {list(providers)}")
    return cls(model_name=model_name, system_prompts=system_prompts, **kwargs)


#Här måste OpenAIProvider exempelvis läggas till ifall det ska användas
__all__ = ["BaseLLMProvider", "OllamaProvider", "create_provider"]