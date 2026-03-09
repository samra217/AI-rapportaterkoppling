import pytest
from fastapi.testclient import TestClient
from src.app import app

client= TestClient(app)

# --- SCRUM-17: Endpoint receives text and responds ---

def test_receive_message_success():
    """Valid message should return 200 with status 'received'."""
    response = client.post("/api/message", json={"text": "This is my report text."})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "received"
    assert "message" in data


def test_receive_message_trims_whitespace():
    """Text with surrounding whitespace should be trimmed and accepted."""
    response = client.post("/api/message", json={"text": "  hello world  "})
    assert response.status_code == 200


# --- SCRUM-18: Input validation ---

def test_empty_text_rejected():
    """Empty string should return 422."""
    response = client.post("/api/message", json={"text": ""})
    assert response.status_code == 422


def test_whitespace_only_text_rejected():
    """Whitespace-only string should return 422."""
    response = client.post("/api/message", json={"text": "     "})
    assert response.status_code == 422


def test_missing_text_field_rejected():
    """Request with no 'text' field should return 422."""
    response = client.post("/api/message", json={})
    assert response.status_code == 422


def test_text_exceeding_max_length_rejected():
    """Text over 10000 characters should return 422."""
    long_text = "a" * 10001
    response = client.post("/api/message", json={"text": long_text})
    assert response.status_code == 422


def test_text_at_max_length_accepted():
    """Text of exactly 10000 characters should be accepted."""
    max_text = "a" * 10000
    response = client.post("/api/message", json={"text": max_text})
    assert response.status_code == 200


def test_wrong_content_type_rejected():
    """Sending plain text instead of JSON should return 422."""
    response = client.post("/api/message", content="some text",
                           headers={"Content-Type": "text/plain"})
    assert response.status_code == 422



# --- Testa att text skickas korrekt mellan frontend och backend ---

def test_feedback_endpoint_exists():
    """
    Verifierar att POST /api/feedback endpointen existerar och är nåbar.
    
    """
    response = client.post("/api/feedback", json={"text": "Detta är en testrapport."})
    assert response.status_code == 200


def test_feedback_endpoint_returns_stream():
    """
    Verifierar att /api/feedback returnerar en SSE-ström (text/event-stream).
    Frontend förväntar sig detta format för att kunna läsa tokens en efter en.
    """
    response = client.post("/api/feedback", json={"text": "Detta är en testrapport."})
    assert "text/event-stream" in response.headers["content-type"]


def test_feedback_endpoint_rejects_empty_text():
    """
    Verifierar att /api/feedback avvisar tom text med statuskod 422.
    Samma validering som /api/message — ingen tom text ska nå LLM:en.
    """
    response = client.post("/api/feedback", json={"text": ""})
    assert response.status_code == 422


def test_feedback_endpoint_rejects_missing_text():
    """
    Verifierar att /api/feedback avvisar en förfrågan utan textfält med 422.
   
    """
    response = client.post("/api/feedback", json={})
    assert response.status_code == 422


def test_feedback_endpoint_rejects_whitespace_only():
    """
    Verifierar att /api/feedback avvisar text som bara innehåller mellanslag.
    
    """
    response = client.post("/api/feedback", json={"text": "     "})
    assert response.status_code == 422


def test_feedback_accepts_optional_feedback_type():
    """
    Verifierar att /api/feedback accepterar valfritt feedback_type fält.
    Utan detta fält ska 'general' användas som standard.
    """
    response = client.post("/api/feedback", json={
        "text": "Detta är en testrapport.",
        "feedback_type": "general"
    })
    assert response.status_code == 200