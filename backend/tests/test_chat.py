import pytest
import json
from unittest.mock import patch
from fastapi.testclient import TestClient
from src.app import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_llm():
    async def mock_stream(*args, **kwargs):
        yield f"data: {json.dumps({'token': 'test'})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"

    with patch("src.app.llm") as m:
        m.stream_response = mock_stream
        yield m


FEEDBACK_PAYLOAD = {"text": "Detta är en testrapport.", "feedback_type": "general"}

# --- SCRUM-17: Endpoint receives text and responds ---

def test_receive_message_success(client):
    response = client.post("/api/message", json={"text": "This is my report text."})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "received"
    assert "message" in data


def test_receive_message_trims_whitespace(client):
    response = client.post("/api/message", json={"text": "  hello world  "})
    assert response.status_code == 200


# --- SCRUM-18: Input validation ---

def test_empty_text_rejected(client):
    response = client.post("/api/message", json={"text": ""})
    assert response.status_code == 422


def test_whitespace_only_text_rejected(client):
    response = client.post("/api/message", json={"text": "     "})
    assert response.status_code == 422


def test_missing_text_field_rejected(client):
    response = client.post("/api/message", json={})
    assert response.status_code == 422


def test_text_exceeding_max_length_rejected(client):
    response = client.post("/api/message", json={"text": "a" * 10001})
    assert response.status_code == 422


def test_text_at_max_length_accepted(client):
    response = client.post("/api/message", json={"text": "a" * 10000})
    assert response.status_code == 200


def test_wrong_content_type_rejected(client):
    response = client.post("/api/message", content="some text",
                           headers={"Content-Type": "text/plain"})
    assert response.status_code == 422


# --- Feedback endpoint ---

def test_feedback_endpoint_exists(client, mock_llm):
    client.cookies.set("rag_variant", "false")
    response = client.post("/api/feedback", json=FEEDBACK_PAYLOAD)
    assert response.status_code == 200


def test_feedback_endpoint_returns_stream(client, mock_llm):
    client.cookies.set("rag_variant", "false")
    response = client.post("/api/feedback", json=FEEDBACK_PAYLOAD)
    assert "text/event-stream" in response.headers["content-type"]


def test_feedback_endpoint_rejects_empty_text(client):
    client.cookies.set("rag_variant", "false")
    response = client.post("/api/feedback", json={"text": ""})
    assert response.status_code == 422


def test_feedback_endpoint_rejects_missing_text(client):
    client.cookies.set("rag_variant", "false")
    response = client.post("/api/feedback", json={})
    assert response.status_code == 422


def test_feedback_endpoint_rejects_whitespace_only(client):
    client.cookies.set("rag_variant", "false")
    response = client.post("/api/feedback", json={"text": "     "})
    assert response.status_code == 422


def test_feedback_accepts_optional_feedback_type(client, mock_llm):
    client.cookies.set("rag_variant", "false")
    response = client.post("/api/feedback", json=FEEDBACK_PAYLOAD)
    assert response.status_code == 200