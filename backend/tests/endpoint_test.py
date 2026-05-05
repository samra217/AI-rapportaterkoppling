import asyncio
import pytest
import json
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient

from src.app import app, _run_rag_pipeline, _status_event
from src.message_models import MessageRequest, ModelChangeRequest


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def feedback_request():

    return {"text": "Det var en gång...", "feedback_type": "general"}

@pytest.fixture
def feedback_request_with_rag():
    return {"text": "Det var en gång...", "feedback_type": "general"}

@pytest.fixture
def model_change_request():
    return {"model_name": "gemini-2.5-flash", "provider_name": "gemini"}

@pytest.fixture
def mock_pinecone_results():
    return {
        "matches": [
            {"metadata": {"text": "Relevant kursmaterial 1"}},
            {"metadata": {"text": "Relevant kursmaterial 2"}},
            {"metadata": {}},  # saknar text — ska filtreras bort
        ]
    }


# ── _status_event ─────────────────────────────────────────────────────────────

def test_status_event_format():
    result = _status_event("Testar...")
    assert result.startswith("data: ")
    assert result.endswith("\n\n")

def test_status_event_contains_message():
    result = _status_event("Analyserar texten...")
    payload = json.loads(result.removeprefix("data: ").strip())
    assert payload["type"] == "status"
    assert payload["message"] == "Analyserar texten..."


# ── /api/change_model ─────────────────────────────────────────────────────────

def test_change_model_returns_confirmation(client, model_change_request):
    with patch("src.app.create_provider", return_value=MagicMock()):
        response = client.post("/api/change_model", json=model_change_request)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "model_changed"
    assert "gemini-2.5-flash" in body["message"]

def test_change_model_calls_create_provider(client, model_change_request):
    with patch("src.app.create_provider", return_value=MagicMock()) as mock_create:
        client.post("/api/change_model", json=model_change_request)

    mock_create.assert_called_once_with(
        provider="gemini",
        model_name="gemini-2.5-flash",
        system_prompts=mock_create.call_args.kwargs["system_prompts"],
    )


# ── /api/feedback (utan RAG) ──────────────────────────────────────────────────

def test_feedback_streams_response(client, feedback_request):
    client.cookies.set("rag_variant", "false")
    async def mock_stream(*args, **kwargs):
        yield f"data: {json.dumps({'type': 'chunk', 'content': 'Hej!'})}\n\n"

    with patch("src.app.llm") as mock_llm:
        mock_llm.stream_response = mock_stream
        response = client.post("/api/feedback", json=feedback_request)

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]

def test_feedback_without_rag_skips_pipeline(client, feedback_request):
    client.cookies.set("rag_variant", "false")
    async def mock_stream(*args, **kwargs):
        yield f"data: {json.dumps({'type': 'chunk', 'content': 'OK'})}\n\n"

    async def mock_pipeline(request, queue):
        return []

    with patch("src.app.llm") as mock_llm, \
         patch("src.app._run_rag_pipeline", side_effect=mock_pipeline) as mock_rag:
        mock_llm.stream_response = mock_stream
        client.post("/api/feedback", json=feedback_request)

    mock_rag.assert_not_called()


# ── /api/feedback (med RAG) ───────────────────────────────────────────────────

def test_feedback_with_rag_calls_pipeline(client, feedback_request_with_rag):
    client.cookies.set("rag_variant", "true")
    async def mock_stream(*args, **kwargs):
        yield f"data: {json.dumps({'type': 'chunk', 'content': 'OK'})}\n\n"

    async def mock_pipeline(request, queue):
        await queue.put(None)  # stoppsignal så _read_queue avslutas
        return ["kontext"]

    with patch("src.app.llm") as mock_llm, \
         patch("src.app._run_rag_pipeline", side_effect=mock_pipeline) as mock_rag:
        mock_llm.stream_response = mock_stream
        client.post("/api/feedback", json=feedback_request_with_rag)

    mock_rag.assert_called_once()

def test_feedback_with_rag_passes_context_to_llm(client, feedback_request_with_rag):
    captured = {}

    async def mock_stream(text, context, feedback_type, session_id):
        captured["context"] = context
        yield f"data: {json.dumps({'type': 'chunk', 'content': 'OK'})}\n\n"

    async def mock_pipeline(request, queue):
        await queue.put(None)
        return ["kursmaterial"]

    with patch("src.app.llm") as mock_llm, \
         patch("src.app._run_rag_pipeline", side_effect=mock_pipeline):
        mock_llm.stream_response = mock_stream
        client.post("/api/feedback", json=feedback_request_with_rag)

    assert captured["context"] == ["kursmaterial"]


# ── _run_rag_pipeline ─────────────────────────────────────────────────────────

async def test_rag_pipeline_returns_context(mock_pinecone_results):
    request = MessageRequest(text="test",  feedback_type="general")
    queue = asyncio.Queue()

    with patch("src.app._embedding_service") as mock_embed, \
         patch("src.app._retrieval_service") as mock_retrieve:
        mock_embed.embed_full_text = AsyncMock(return_value=[[0.1, 0.2]])
        mock_retrieve.retrieve_similar = MagicMock(return_value=mock_pinecone_results)

        result = await _run_rag_pipeline(request, queue)

    assert "Relevant kursmaterial 1" in result
    assert "Relevant kursmaterial 2" in result

async def test_rag_pipeline_filters_matches_without_text(mock_pinecone_results):
    request = MessageRequest(text="test",  feedback_type="general")
    queue = asyncio.Queue()

    with patch("src.app._embedding_service") as mock_embed, \
         patch("src.app._retrieval_service") as mock_retrieve:
        mock_embed.embed_full_text = AsyncMock(return_value=[[0.1, 0.2]])
        mock_retrieve.retrieve_similar = MagicMock(return_value=mock_pinecone_results)

        result = await _run_rag_pipeline(request, queue)

    assert len(result) == 2  # en match saknar "text" och ska filtreras

async def test_rag_pipeline_handles_multiple_embeddings(mock_pinecone_results):
    request = MessageRequest(text="test",  feedback_type="general")
    queue = asyncio.Queue()

    with patch("src.app._embedding_service") as mock_embed, \
         patch("src.app._retrieval_service") as mock_retrieve:
        mock_embed.embed_full_text = AsyncMock(return_value=[[0.1], [0.2], [0.3]])
        mock_retrieve.retrieve_similar = MagicMock(return_value=mock_pinecone_results)

        await _run_rag_pipeline(request, queue)

    assert mock_retrieve.retrieve_similar.call_count == 3