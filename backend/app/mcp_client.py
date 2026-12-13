"""
MCP Client Manager for Yanthruda
Handles connection to the MCP Server over stdio transport using the official Model Context Protocol (MCP) SDK.
Discovers available tools and dispatches tool execution calls from the LLM.
"""

import asyncio
import json
import logging
import os
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from backend.app.config import settings
from backend.app.models import ToolCallInfo, ToolDefinition

logger = logging.getLogger("yanthruda.mcp_client")


class MCPClientManager:
    """
    Manages MCP connection to the FastMCP server subprocess.
    """

    def __init__(self, server_script_path: Optional[Path] = None):
        self.server_script = server_script_path or settings.MCP_SERVER_SCRIPT
        self._tools_cache: List[ToolDefinition] = []
        self._gemini_tools_declaration = None

    def _get_server_params(self) -> StdioServerParameters:
        """Constructs StdioServerParameters pointing to the Python interpreter and server script."""
        python_exec = sys.executable
        return StdioServerParameters(
            command=python_exec,
            args=[str(self.server_script)],
            env={**os.environ, "PYTHONPATH": str(settings.BASE_DIR.parent)}
        )

    async def list_tools(self) -> List[ToolDefinition]:
        """
        Connects to the MCP server, requests tool list via JSON-RPC, and caches them.
        """
        try:
            params = self._get_server_params()
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    mcp_tools_res = await session.list_tools()
                    tools: List[ToolDefinition] = []
                    for t in mcp_tools_res.tools:
                        tools.append(ToolDefinition(
                            name=t.name,
                            description=t.description or "",
                            input_schema=t.inputSchema if hasattr(t, "inputSchema") and t.inputSchema else {}
                        ))
                    self._tools_cache = tools
                    return tools
        except Exception as e:
            logger.warning(f"MCP stdio list_tools failed ({e}), falling back to direct tool inspection")
            return self._fallback_list_tools()

    def _fallback_list_tools(self) -> List[ToolDefinition]:
        """
        Direct inspection fallback if stdio subprocess encounters environment constraints.
        """
        from backend.mcp_server.server import mcp as fastmcp_server
        tools: List[ToolDefinition] = []
        # FastMCP internal tool registry
        if hasattr(fastmcp_server, "_tool_manager") and hasattr(fastmcp_server._tool_manager, "_tools"):
            for name, tool_obj in fastmcp_server._tool_manager._tools.items():
                desc = tool_obj.description if hasattr(tool_obj, "description") else ""
                schema = {}
                if hasattr(tool_obj, "parameters"):
                    schema = tool_obj.parameters
                tools.append(ToolDefinition(name=name, description=desc or "", input_schema=schema))
        elif hasattr(fastmcp_server, "_tools"):
            for name, tool_func in fastmcp_server._tools.items():
                desc = tool_func.__doc__ or ""
                tools.append(ToolDefinition(name=name, description=desc.strip(), input_schema={}))
        self._tools_cache = tools
        return tools

    async def execute_tool(self, name: str, arguments: Dict[str, Any]) -> ToolCallInfo:
        """
        Executes a single tool on the MCP server via stdio client session.
        """
        start_time = time.perf_counter()
        tool_call = ToolCallInfo(
            id=f"call_{int(time.time() * 1000)}_{name}",
            name=name,
            arguments=arguments,
            status="running"
        )

        try:
            params = self._get_server_params()
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(name, arguments)
                    
                    # Process MCP content result
                    output_texts = []
                    if hasattr(result, "content") and result.content:
                        for item in result.content:
                            if hasattr(item, "text"):
                                output_texts.append(item.text)
                            else:
                                output_texts.append(str(item))
                    raw_result = "\n".join(output_texts) if output_texts else str(result)
                    
                    elapsed = (time.perf_counter() - start_time) * 1000
                    tool_call.result = raw_result
                    tool_call.status = "completed"
                    tool_call.duration_ms = round(elapsed, 2)
                    return tool_call

        except Exception as e:
            logger.warning(f"MCP stdio call_tool failed ({e}), trying direct in-process execution")
            return self._fallback_execute_tool(name, arguments, start_time)

    def _fallback_execute_tool(self, name: str, arguments: Dict[str, Any], start_time: float) -> ToolCallInfo:
        """
        In-process tool execution fallback.
        """
        import backend.mcp_server.server as server_module
        tool_call = ToolCallInfo(
            id=f"call_{int(time.time() * 1000)}_{name}",
            name=name,
            arguments=arguments,
            status="running"
        )
        try:
            if hasattr(server_module, name):
                func = getattr(server_module, name)
                res = func(**arguments)
                tool_call.result = str(res)
                tool_call.status = "completed"
            else:
                tool_call.result = json.dumps({"error": f"Tool '{name}' not found on server", "status": "error"})
                tool_call.status = "failed"
        except Exception as err:
            tool_call.result = json.dumps({"error": str(err), "status": "error"})
            tool_call.status = "failed"

        elapsed = (time.perf_counter() - start_time) * 1000
        tool_call.duration_ms = round(elapsed, 2)
        return tool_call

    def get_gemini_tools_declarations(self, tools: List[ToolDefinition]) -> List[Dict[str, Any]]:
        """
        Converts MCP tools to standard function calling declarations compatible with Gemini SDK.
        """
        declarations = []
        for tool in tools:
            schema = tool.input_schema
            properties = schema.get("properties", {})
            required = schema.get("required", [])

            # Format parameters dict for Gemini
            params_schema = {
                "type": "OBJECT",
                "properties": properties,
                "required": required
            }
            declarations.append({
                "name": tool.name,
                "description": tool.description,
                "parameters": params_schema
            })
        return declarations


# Global MCP Client Manager instance
mcp_client = MCPClientManager()

