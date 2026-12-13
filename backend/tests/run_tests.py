"""
Automated Test Runner for Yanthruda
"""

import json
import sys
import unittest
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.mcp_server.server import (
    calculate_expression,
    get_weather,
    save_note,
    search_notes,
    get_system_time,
    fetch_web_content,
)
from fastapi.testclient import TestClient
from backend.main import app


class TestMCPServer(unittest.TestCase):
    def test_calculate_expression_basic(self):
        res = json.loads(calculate_expression("12 * 8 + 4"))
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["result"], 100)

    def test_calculate_expression_advanced(self):
        res = json.loads(calculate_expression("sqrt(144) + abs(-25) + round(3.14159, 2)"))
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["result"], 40.14)

    def test_calculate_expression_invalid(self):
        res = json.loads(calculate_expression("invalid_syntax((("))
        self.assertEqual(res["status"], "error")

    def test_get_weather(self):
        res = json.loads(get_weather("Tokyo"))
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["city"], "Tokyo")
        self.assertIn("temperature", res)
        self.assertIn("condition", res)
        self.assertEqual(len(res["forecast"]), 3)

    def test_notes_workflow(self):
        save_res = json.loads(save_note("Test Note", "Persistent content", "test"))
        self.assertEqual(save_res["status"], "success")
        self.assertEqual(save_res["note"]["title"], "Test Note")

        search_res = json.loads(search_notes("Test Note"))
        self.assertEqual(search_res["status"], "success")
        self.assertGreaterEqual(search_res["total_found"], 1)

    def test_system_time(self):
        res = json.loads(get_system_time())
        self.assertEqual(res["status"], "success")
        self.assertIn("current_time", res)


class TestFastAPIEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertGreater(data["mcp_tools_count"], 0)
        self.assertIn("calculate_expression", data["tools"])

    def test_tools_endpoint(self):
        response = self.client.get("/api/tools")
        self.assertEqual(response.status_code, 200)
        tools = response.json()
        self.assertGreaterEqual(len(tools), 5)

    def test_direct_tool_execution(self):
        payload = {
            "name": "calculate_expression",
            "arguments": {"expression": "250 * 4"}
        }
        response = self.client.post("/api/tools/execute", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["name"], "calculate_expression")
        self.assertEqual(data["status"], "completed")
        self.assertIn("1000", data["result"])

    def test_chat_endpoint_math_query(self):
        payload = {
            "message": "Calculate 45 * 20",
            "stream": False
        }
        response = self.client.post("/api/chat", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("message", data)
        self.assertGreaterEqual(len(data["tool_calls"]), 1)
        self.assertEqual(data["tool_calls"][0]["name"], "calculate_expression")
        self.assertIn("900", data["message"])

    def test_chat_endpoint_weather_query(self):
        payload = {
            "message": "What is the weather in Paris?",
            "stream": False
        }
        response = self.client.post("/api/chat", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("message", data)
        self.assertGreaterEqual(len(data["tool_calls"]), 1)
        self.assertEqual(data["tool_calls"][0]["name"], "get_weather")
        self.assertIn("Paris", data["message"])


if __name__ == "__main__":
    unittest.main()

