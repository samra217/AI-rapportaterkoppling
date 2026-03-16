import pytest
import asyncio
import json

from src.llm import create_provider
from src.message_models import MessageRequest

# --- Fixtures ---

@pytest.fixture
def llm_instance():
    system_prompts = {"general": "Du är en hjälpsam AI."}
    return create_provider("ollama","mistral:7B",system_prompts=system_prompts)


@pytest.fixture
def sample_request():
    return MessageRequest(text="Detta är en testtext.", feedback_type="general")


# --- Tests for helpers ---

def test_create_system_prompt_includes_context(llm_instance):
    prompt = llm_instance._build_system_prompt("System prompt", "Här är kontexten")
    assert "System prompt" in prompt
    assert "Här är kontexten" in prompt
    assert "Om svaret inte finns i kontexten" in prompt


def test_create_payload_structure(llm_instance):
    system_prompt = "Test prompt"
    text = "User text"
    payload = llm_instance._build_payload(system_prompt, text)
    assert payload["model"] == "mistral:7B"
    assert payload["messages"][0]["role"] == "system"
    assert payload["messages"][0]["content"] == system_prompt
    assert payload["messages"][1]["role"] == "user"
    assert payload["messages"][1]["content"] == text
    assert payload["stream"] is True


# --- Async tests for stream_response ---
#	•	Säkerställer att LLM korrekt strömmar varje token via SSE, precis som frontend förväntar sig.
@pytest.mark.asyncio
async def test_stream_response_yields_tokens(monkeypatch, llm_instance, sample_request):
    """
    Mock httpx.AsyncClient to simulate streaming from Ollama API
    """
    class MockResponse:
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            pass
        async def aiter_lines(self):
            # Simulerar 2 tokens och sedan "done"
            lines = [
                "",
                json.dumps({"message": {"content": "Hej"}}),
                json.dumps({"message": {"content": " världen"}}),
                json.dumps({"done": True}),
            ]
            for line in lines:
                yield line
        def raise_for_status(self):
            return

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            pass
        def stream(self, *args, **kwargs):
            return MockResponse()

    # Patch httpx.AsyncClient
    monkeypatch.setattr("src.llm.ollama_provider.httpx.AsyncClient", MockClient)

    context = []
    tokens = []
    async for chunk in llm_instance.stream_response(
        text=sample_request.text,
        context=context,
        feedback_type=sample_request.feedback_type
    ):
        if not chunk.strip():
            continue
        if chunk.startswith("data: "):
            payload_json = chunk[len("data: "):].strip()
            data = json.loads(payload_json)
            if "token" in data:
                tokens.append(data["token"])

    # Kontrollera att vi fick rätt tokens
    assert tokens == ["Hej", " världen"]



#Säkerställer att LLM korrekt signalerar slut på stream.
@pytest.mark.asyncio
async def test_stream_response_done_signal(monkeypatch, llm_instance, sample_request):
    """
    Kontrollera att "done" flag returneras
    """
    class MockResponse:
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            pass
        async def aiter_lines(self):
            yield json.dumps({"done": True})
        def raise_for_status(self):
            return

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            pass
        def stream(self, *args, **kwargs):
            return MockResponse()

    # Patch httpx.AsyncClient
    monkeypatch.setattr("src.llm.ollama_provider.httpx.AsyncClient", MockClient)

    async for chunk in llm_instance.stream_response(
        text=sample_request.text,
        context=[],
        feedback_type=sample_request.feedback_type
    ):
        if not chunk.strip():
            continue
        if chunk.startswith("data: "):
            payload_json = chunk[len("data: "):].strip()
            data = json.loads(payload_json)
            if "done" in data:
                assert data["done"] is True

        assert "done" in data
        assert data["done"] is True