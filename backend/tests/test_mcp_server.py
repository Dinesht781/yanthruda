"""
Tests for MCP Server Tools (Calculator, Weather, Notes, Time, Web)
"""

import json
import pytest
from backend.mcp_server.server import (
    calculate_expression,
    get_weather,
    save_note,
    search_notes,
    get_system_time,
)


def test_calculate_expression_basic():
    res = json.loads(calculate_expression("12 * 8 + 4"))
    assert res["status"] == "success"
    assert res["result"] == 100


def test_calculate_expression_advanced():
    res = json.loads(calculate_expression("sqrt(144) + abs(-25) + round(3.14159, 2)"))
    assert res["status"] == "success"
    assert res["result"] == 40.14


def test_calculate_expression_invalid():
    res = json.loads(calculate_expression("invalid_func(123)"))
    assert res["status"] == "error"
    assert "error" in res


def test_get_weather():
    res = json.loads(get_weather("Tokyo"))
    assert res["status"] == "success"
    assert res["city"] == "Tokyo"
    assert "temperature" in res
    assert "condition" in res
    assert len(res["forecast"]) == 3


def test_notes_workflow():
    # Save a note
    save_res = json.loads(save_note("Unit Test Note", "Testing MCP notes persistence", "test"))
    assert save_res["status"] == "success"
    assert save_res["note"]["title"] == "Unit Test Note"

    # Search the note
    search_res = json.loads(search_notes("Unit Test"))
    assert search_res["status"] == "success"
    assert search_res["total_found"] >= 1


def test_system_time():
    res = json.loads(get_system_time())
    assert res["status"] == "success"
    assert "current_time" in res
    assert "iso_timestamp" in res

