"""
FastAPI Routes for Yanthruda
"""

import json
from datetime import datetime, timezone
from typing import Any, Dict, List
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from backend.app.config import settings
from backend.app.models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    ToolCallInfo,
    ToolDefinition,
)
from backend.app.mcp_client import mcp_client
from backend.app.llm_service import llm_service

router = APIRouter(prefix="/api")


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Returns application health, LLM configuration, and active MCP tools count."""
    tools = await mcp_client.list_tools()
    tool_names = [t.name for t in tools]
    
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        llm_configured=bool(settings.GEMINI_API_KEY),
        default_model=settings.DEFAULT_MODEL,
        mcp_tools_count=len(tools),
        tools=tool_names,
        server_time=datetime.now(timezone.utc).isoformat()
    )


@router.get("/tools", response_model=List[ToolDefinition])
async def get_tools():
    """Returns all available MCP tools and their parameter schemas."""
    tools = await mcp_client.list_tools()
    return tools


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Standard chat completion endpoint.
    Invokes LLM with MCP tools and returns final response along with tool execution logs.
    """
    try:
        response = await llm_service.chat(request)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")


@router.post("/chat/stream")
async def chat_stream_endpoint(request: ChatRequest):
    """
    Server-Sent Events (SSE) streaming chat endpoint.
    Streams tool execution events and message tokens in real-time.
    """
    return StreamingResponse(
        llm_service.stream_chat(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.post("/tools/execute")
async def execute_tool_direct(payload: Dict[str, Any]):
    """
    Directly execute an MCP tool for inspection, testing, or debugging.
    Body: {"name": "calculate_expression", "arguments": {"expression": "25 * 4"}}
    """
    name = payload.get("name")
    arguments = payload.get("arguments", {})
    if not name:
        raise HTTPException(status_code=400, detail="Missing tool 'name' parameter")
    
    result = await mcp_client.execute_tool(name, arguments)
    return result

