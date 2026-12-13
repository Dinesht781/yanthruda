"""
Tests for FastAPI API Endpoints
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["mcp_tools_count"] > 0
    assert "calculate_expression" in data["tools"]
    assert "get_weather" in data["tools"]


def test_tools_endpoint():
    response = client.get("/api/tools")
    assert response.status_code == 200
    tools = response.json()
    assert len(tools) >= 5
    tool_names = [t["name"] for t in tools]
    assert "calculate_expression" in tool_names
    assert "get_weather" in tool_names
    assert "fetch_web_content" in tool_names
    assert "save_note" in tool_names


def test_direct_tool_execution():
    payload = {
        "name": "calculate_expression",
        "arguments": {"expression": "250 * 4"}
    }
    response = client.post("/api/tools/execute", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "calculate_expression"
    assert data["status"] == "completed"
    assert "1000" in data["result"]


def test_chat_endpoint_math_query():
    payload = {
        "message": "Calculate 45 * 20",
        "stream": False
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert len(data["tool_calls"]) >= 1
    assert data["tool_calls"][0]["name"] == "calculate_expression"
    assert "900" in data["message"]


def test_chat_endpoint_weather_query():
    payload = {
        "message": "What is the weather in Paris?",
        "stream": False
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert len(data["tool_calls"]) >= 1
    assert data["tool_calls"][0]["name"] == "get_weather"
    assert "Paris" in data["message"]


def test_root_serves_revamped_spa():
    response = client.get("/")
    assert response.status_code == 200
    assert "My Conversations" in response.text
    assert "New Chat" in response.text


def test_chat_endpoint_missing_api_key_guidance(monkeypatch):
    from backend.app.config import settings
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "")
    payload = {
        "message": "Who won the world cup in 2011?",
        "stream": False
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_error"] is True
    assert "Gemini API Key Not Configured" in data["message"]
    assert "Settings" in data["message"]


def test_chat_endpoint_invalid_api_key_guidance(monkeypatch):
    from backend.app.llm_service import llm_service

    async def fail_gemini(*args, **kwargs):
        raise Exception("401 API_KEY_INVALID: API key not valid")

    monkeypatch.setattr(llm_service, "_chat_with_gemini", fail_gemini)
    payload = {
        "message": "Explain photosynthesis briefly",
        "api_key": "invalid-test-key",
        "stream": False
    }
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_error"] is True
    assert "Invalid or Unauthorized Gemini API Key" in data["message"]
    assert "What to do:" in data["message"]


