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