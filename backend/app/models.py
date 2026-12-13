"""
Pydantic Models for Yanthruda Chat Application
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone


class MessageRole:
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class ToolCallInfo(BaseModel):
    id: str = Field(default="", description="Unique identifier for the tool call")
    name: str = Field(..., description="Name of the MCP tool called")
    arguments: Dict[str, Any] = Field(default_factory=dict, description="Arguments passed to the tool")
    result: Optional[str] = Field(default=None, description="Raw result output string returned by MCP tool")
    status: str = Field(default="completed", description="'pending', 'running', 'completed', or 'failed'")
    duration_ms: Optional[float] = Field(default=None, description="Execution time in milliseconds")


class ChatMessage(BaseModel):
    role: str = Field(..., description="'user', 'assistant', 'system', or 'tool'")
    content: str = Field(..., description="Message text content")
    tool_calls: Optional[List[ToolCallInfo]] = Field(default=None, description="Tool calls executed for this message")
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ChatRequest(BaseModel):
    message: str = Field(..., description="User prompt or question")
    history: Optional[List[ChatMessage]] = Field(default_factory=list, description="Previous conversation messages")
    model: Optional[str] = Field(default="gemini-3.7-flash", description="LLM model name to invoke")
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=2.0, description="Sampling temperature")
    api_key: Optional[str] = Field(default=None, description="Optional per-request API key override")
    system_instruction: Optional[str] = Field(
        default="You are Yanthruda, an intelligent, helpful, and capable AI assistant equipped with real-time MCP tools. When asked a question that can benefit from tools (like calculations, live weather, web content fetching, notes management, or system time), always use the available MCP tools to provide accurate, reliable answers.",
        description="System prompt instruction"
    )
    stream: Optional[bool] = Field(default=False, description="Whether to stream response tokens")


class ChatResponse(BaseModel):
    message: str = Field(..., description="LLM final assistant response")
    model: str = Field(..., description="Model used for generation")
    tool_calls: List[ToolCallInfo] = Field(default_factory=list, description="Executed MCP tool calls")
    execution_time_ms: float = Field(..., description="Total round-trip time in milliseconds")
    is_error: bool = Field(default=False, description="Whether the response represents a configuration or connection error")
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ToolDefinition(BaseModel):
    name: str
    description: str
    input_schema: Dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    llm_configured: bool
    default_model: str
    mcp_tools_count: int
    tools: List[str]
    server_time: str

