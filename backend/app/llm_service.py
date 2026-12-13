"""
LLM Service for Yanthruda
Manages interactions with Gemini (gemini-3.7-flash) and coordinates function-calling with the MCP Server.
Also provides a local intelligent mock engine fallback when GEMINI_API_KEY is not configured.
"""

import asyncio
import json
import logging
import re
import time
from typing import AsyncGenerator, Dict, List, Optional, Tuple, Any

from google import genai
from google.genai import types

from backend.app.config import settings
from backend.app.models import (
    ChatMessage,
    ChatRequest,
    ChatResponse,
    MessageRole,
    ToolCallInfo,
)
from backend.app.mcp_client import mcp_client

logger = logging.getLogger("yanthruda.llm_service")


class LLMService:
    def __init__(self):
        pass

    def _get_genai_client(self, api_key_override: Optional[str] = None) -> Optional[genai.Client]:
        key = api_key_override or settings.GEMINI_API_KEY or ""
        if not key:
            return None
        try:
            return genai.Client(api_key=key)
        except Exception as e:
            logger.error(f"Failed to initialize Google GenAI client: {e}")
            return None

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """
        Process a user question, call MCP tools if needed, and return the final answer.
        """
        start_time = time.perf_counter()
        api_key = request.api_key or settings.GEMINI_API_KEY or ""
        client = self._get_genai_client(api_key)

        # If Gemini client is available, run Gemini Function Calling loop
        if client:
            try:
                return await self._chat_with_gemini(client, request, start_time)
            except Exception as e:
                logger.warning(f"Gemini generation error: {e}")
                return self._build_error_response(
                    error=e,
                    model_name=request.model or settings.DEFAULT_MODEL,
                    start_time=start_time,
                )

        # No API key configured: run direct local MCP tools if applicable, or guide the user
        return await self._fallback_chat(request, start_time)

    async def _chat_with_gemini(self, client: genai.Client, request: ChatRequest, start_time: float) -> ChatResponse:
        """
        Executes multi-turn conversation with Gemini 3.7 Flash using MCP tools.
        """
        # 1. Fetch available MCP tools
        tools_list = await mcp_client.list_tools()

        # Build function declarations for Gemini tools
        fn_declarations = []
        for t in tools_list:
            fn_declarations.append(
                types.FunctionDeclaration(
                    name=t.name,
                    description=t.description,
                    parameters=t.input_schema if t.input_schema else None
                )
            )

        gemini_tools = [types.Tool(function_declarations=fn_declarations)] if fn_declarations else None

        # Build contents from history + current message
        contents: List[types.Content] = []
        for msg in request.history:
            role = "user" if msg.role == MessageRole.USER else "model"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg.content)]))

        contents.append(types.Content(role="user", parts=[types.Part.from_text(text=request.message)]))

        model_name = request.model or settings.DEFAULT_MODEL
        if "gemini-2" in model_name or "gemini-1.5" in model_name:
            model_name = "gemini-3.7-flash"

        config = types.GenerateContentConfig(
            system_instruction=request.system_instruction,
            temperature=request.temperature,
            tools=gemini_tools,
        )

        executed_tool_calls: List[ToolCallInfo] = []
        max_tool_turns = 5

        response = await asyncio.to_thread(
            client.models.generate_content,
            model=model_name,
            contents=contents,
            config=config,
        )

        turns = 0
        while response.function_calls and turns < max_tool_turns:
            turns += 1
            if response.candidates and response.candidates[0].content:
                contents.append(response.candidates[0].content)

            tool_response_parts = []
            for fc in response.function_calls:
                call_args = dict(fc.args) if fc.args else {}
                logger.info(f"LLM requested MCP tool: {fc.name} with args: {call_args}")

                tool_info = await mcp_client.execute_tool(fc.name, call_args)
                executed_tool_calls.append(tool_info)

                res_content = tool_info.result or ""
                try:
                    res_json = json.loads(res_content)
                except Exception:
                    res_json = {"output": res_content}

                tool_response_parts.append(
                    types.Part.from_function_response(
                        name=fc.name,
                        response={"result": res_json}
                    )
                )

            contents.append(types.Content(role="user", parts=tool_response_parts))

            response = await asyncio.to_thread(
                client.models.generate_content,
                model=model_name,
                contents=contents,
                config=config,
            )

        # If the model still wants to call tools after hitting the turn cap, force a final text answer
        if response.function_calls:
            if response.candidates and response.candidates[0].content:
                contents.append(response.candidates[0].content)
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text="Provide your final answer to the user based on the tool outputs gathered so far, or explain clearly if an external source could not be accessed.")],
                )
            )
            final_config = types.GenerateContentConfig(
                system_instruction=request.system_instruction,
                temperature=request.temperature,
                tools=None,
            )
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=model_name,
                contents=contents,
                config=final_config,
            )

        final_text = self._extract_response_text(response) or "No response generated."

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return ChatResponse(
            message=final_text,
            model=model_name,
            tool_calls=executed_tool_calls,
            execution_time_ms=elapsed_ms,
        )

    @staticmethod
    def _extract_response_text(response: Any) -> str:
        """Extracts text parts from a GenerateContentResponse without logging non-text warnings."""
        if not getattr(response, "candidates", None):
            return ""
        content = response.candidates[0].content
        if not content or not getattr(content, "parts", None):
            return ""
        text_chunks = [part.text for part in content.parts if getattr(part, "text", None)]
        return "".join(text_chunks).strip()

    async def _fallback_chat(self, request: ChatRequest, start_time: float) -> ChatResponse:
        """
        Local Smart MCP Engine: Analyzes intent, executes the matching MCP tool,
        and constructs an informative formatted response.
        """
        query = request.message.strip()
        q_lower = query.lower()
        tool_calls: List[ToolCallInfo] = []
        assistant_reply = ""

        # 1. Weather detection
        if "weather" in q_lower or "forecast" in q_lower or ("temperature" in q_lower and not any(op in query for op in ['+', '*', '/'])):
            city_match = re.search(r'(?:in|for|at|of)\s+([A-Za-z\s]+?)(?:\?|$|\.|\,)', query, re.IGNORECASE)
            city = city_match.group(1).strip() if city_match else "Hyderabad"
            tool_info = await mcp_client.execute_tool("get_weather", {"city": city})
            tool_calls.append(tool_info)
            try:
                w = json.loads(tool_info.result)
                assistant_reply = (
                    f"### Weather in {w.get('city')}\n\n"
                    f"- **Temperature**: {w.get('temperature')}\n"
                    f"- **Condition**: {w.get('condition')}\n"
                    f"- **Humidity**: {w.get('humidity')}\n"
                    f"- **Wind Speed**: {w.get('wind_speed')}\n\n"
                    f"**3-Day Forecast:**\n"
                )
                for day in w.get("forecast", []):
                    assistant_reply += f"- **{day.get('day')}**: {day.get('high')} / {day.get('low')} ({day.get('condition')})\n"
            except Exception:
                assistant_reply = f"Weather data retrieved: {tool_info.result}"

        # 2. Web content fetch detection
        elif "http://" in query or "https://" in query or ("fetch" in q_lower and ("page" in q_lower or "url" in q_lower or "site" in q_lower or "content" in q_lower)):
            url_match = re.search(r'(https?://[^\s]+)', query)
            url = url_match.group(1) if url_match else "https://example.com"
            tool_info = await mcp_client.execute_tool("fetch_web_content", {"url": url, "max_chars": 1500})
            tool_calls.append(tool_info)
            try:
                data = json.loads(tool_info.result)
                if data.get("status") == "success":
                    assistant_reply = (
                        f"### Web Page Summary\n\n"
                        f"**Title**: {data.get('title')}\n"
                        f"**URL**: {data.get('url')}\n\n"
                        f"**Extracted Content:**\n\n> {data.get('content')}"
                    )
                else:
                    assistant_reply = f"Could not fetch URL: {data.get('error')}"
            except Exception:
                assistant_reply = f"Web content: {tool_info.result}"

        # 3. Note saving detection
        elif "save note" in q_lower or "create note" in q_lower or "add note" in q_lower or "take note" in q_lower:
            title_match = re.search(r'(?:title|titled|about)\s+[\'"]?([^\'"]+)[\'"]?', query, re.IGNORECASE)
            title = title_match.group(1).strip() if title_match else "Quick Note"
            content = query
            tool_info = await mcp_client.execute_tool("save_note", {"title": title, "content": content, "category": "general"})
            tool_calls.append(tool_info)
            assistant_reply = f"I have saved your note via the MCP Notes tool!\n\n- **Title**: {title}\n- **Content**: {content}"

        # 4. Note searching detection
        elif "notes" in q_lower or "search notes" in q_lower or "find note" in q_lower or "list notes" in q_lower:
            search_query = re.sub(r'(show|list|find|search|get|my|all|notes?)\s*', '', q_lower).strip()
            tool_info = await mcp_client.execute_tool("search_notes", {"query": search_query})
            tool_calls.append(tool_info)
            try:
                data = json.loads(tool_info.result)
                notes = data.get("notes", [])
                if notes:
                    assistant_reply = f"Found **{len(notes)}** note(s) in your MCP storage:\n\n"
                    for n in notes:
                        assistant_reply += f"- **{n.get('title')}** `[{n.get('category')}]`: {n.get('content')}\n"
                else:
                    assistant_reply = "No notes found matching your search query."
            except Exception:
                assistant_reply = f"Notes result: {tool_info.result}"

        # 5. System time / date detection
        elif "time" in q_lower or "date" in q_lower or "day is today" in q_lower or "today's day" in q_lower:
            tool_info = await mcp_client.execute_tool("get_system_time", {})
            tool_calls.append(tool_info)
            try:
                t_data = json.loads(tool_info.result)
                assistant_reply = f"Current system time is **{t_data.get('current_time')}** ({t_data.get('day_of_week')})."
            except Exception:
                assistant_reply = f"System time: {tool_info.result}"

        # 6. Math / Calculation detection
        elif any(op in query for op in ['+', '*', '/', '^', '%']) or "calculate" in q_lower or "compute" in q_lower or "sqrt(" in q_lower:
            math_match = re.search(r'(?:calculate|compute|solve|how much is|what is)?\s*([0-9\.\+\-\*\/\(\)\^\%\s\w]+)', query, re.IGNORECASE)
            raw_expr = math_match.group(1) if math_match else query
            expr = re.sub(r'[^\d\.\+\-\*\/\(\)\^\%\s\w]', '', raw_expr).strip()
            if expr:
                tool_info = await mcp_client.execute_tool("calculate_expression", {"expression": expr})
                tool_calls.append(tool_info)
                try:
                    res_data = json.loads(tool_info.result)
                    if res_data.get("status") == "success":
                        assistant_reply = f"Here is the calculation result:\n\n**`{expr}`** = **`{res_data.get('result')}`**"
                    else:
                        assistant_reply = f"Error evaluating `{expr}`: {res_data.get('error')}"
                except Exception:
                    assistant_reply = f"Calculated: {tool_info.result}"

        # 7. No Gemini API key configured and query did not match a direct offline MCP tool
        else:
            assistant_reply = (
                "### Gemini API Key Not Configured\n\n"
                "I couldn't answer your question with an LLM because no **Gemini API key** is set on the server or in your browser settings.\n\n"
                "**How to fix this:**\n"
                "1. Get an API key from [Google AI Studio](https://aistudio.google.com/apikey).\n"
                "2. **Option A (UI Settings):** Click **Settings (⚙️)** in the header and paste your Gemini API key.\n"
                "3. **Option B (`backend/.env`):** Add `GEMINI_API_KEY=your_api_key_here` to `backend/.env` and restart the backend (`python run.py`).\n\n"
                "*Tip: Direct offline MCP tool commands (like math calculations, weather lookups, notes, or system time) still work without an API key.*"
            )
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            return ChatResponse(
                message=assistant_reply,
                model="unconfigured",
                tool_calls=tool_calls,
                execution_time_ms=elapsed_ms,
                is_error=True,
            )

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return ChatResponse(
            message=assistant_reply,
            model="mcp-smart-engine (Offline Tool)",
            tool_calls=tool_calls,
            execution_time_ms=elapsed_ms,
        )

    def _build_error_response(self, error: Exception, model_name: str, start_time: float) -> ChatResponse:
        """
        Translates LLM or connection exceptions into clear, actionable guidance for the user.
        """
        err_text = str(error)
        err_lower = err_text.lower()

        if any(tok in err_lower for tok in ("api_key_invalid", "api key not valid", "invalid api key", "401", "403", "unauthorized", "permission_denied")):
            title = "Invalid or Unauthorized Gemini API Key"
            steps = (
                "1. Open **Settings (⚙️)** (or `backend/.env`) and verify your `GEMINI_API_KEY` has no extra spaces or typos.\n"
                "2. Confirm the key is active and enabled for the Gemini API in [Google AI Studio](https://aistudio.google.com/apikey).\n"
                "3. If you updated `backend/.env`, restart the backend (`python run.py`)."
            )
        elif any(tok in err_lower for tok in ("429", "resource_exhausted", "quota", "rate limit")):
            title = "Gemini API Quota or Rate Limit Reached"
            steps = (
                "1. Wait a few moments and retry your message.\n"
                "2. Check your usage quota and billing limits in Google AI Studio.\n"
                "3. Try switching to a lighter model (such as `gemini-3.5-flash-lite`) in **Settings (⚙️)**."
            )
        elif any(tok in err_lower for tok in ("404", "not_found", "not found", "is not supported")):
            title = f"Model `{model_name}` Is Unavailable"
            steps = (
                "1. Open **Settings (⚙️)** and choose another model (e.g. `gemini-3.7-flash`).\n"
                "2. Or update `DEFAULT_MODEL` in `backend/.env` and restart the backend."
            )
        elif any(tok in err_lower for tok in ("timeout", "timed out", "connect", "connection", "dns", "getaddrinfo", "ssl", "network")):
            title = "Unable to Reach the Gemini API"
            steps = (
                "1. Check your internet connection, VPN, or corporate proxy/firewall settings.\n"
                "2. Verify outbound HTTPS access to `generativelanguage.googleapis.com`.\n"
                "3. Retry once connectivity is restored."
            )
        else:
            title = "Unable to Connect to the LLM Service"
            steps = (
                "1. Verify your `GEMINI_API_KEY` in **Settings (⚙️)** or `backend/.env`.\n"
                "2. Confirm the selected model in **Settings (⚙️)** is valid.\n"
                "3. Check the backend terminal logs for full request diagnostics."
            )

        message = (
            f"### {title}\n\n"
            f"Your request could not be completed by **{model_name}**.\n\n"
            f"**What to do:**\n{steps}\n\n"
            f"**Error details:** `{err_text}`"
        )
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return ChatResponse(
            message=message,
            model=model_name,
            tool_calls=[],
            execution_time_ms=elapsed_ms,
            is_error=True,
        )

    async def stream_chat(self, request: ChatRequest) -> AsyncGenerator[str, None]:
        """
        Streams chat events (SSE format) including tool execution notices and final text tokens.
        """
        try:
            response = await self.chat(request)

            if response.tool_calls:
                for tc in response.tool_calls:
                    event_data = {
                        "type": "tool_call",
                        "tool": tc.model_dump()
                    }
                    yield f"data: {json.dumps(event_data)}\n\n"
                    await asyncio.sleep(0.05)

            words = response.message.split(" ")
            for i, word in enumerate(words):
                chunk = word + (" " if i < len(words) - 1 else "")
                event_data = {
                    "type": "text_delta",
                    "delta": chunk
                }
                yield f"data: {json.dumps(event_data)}\n\n"
                await asyncio.sleep(0.015)

            done_data = {
                "type": "done",
                "model": response.model,
                "execution_time_ms": response.execution_time_ms,
                "is_error": response.is_error,
            }
            yield f"data: {json.dumps(done_data)}\n\n"
        except Exception as e:
            logger.exception("Unexpected error during stream_chat")
            err_resp = self._build_error_response(
                error=e,
                model_name=request.model or settings.DEFAULT_MODEL,
                start_time=time.perf_counter(),
            )
            yield f"data: {json.dumps({'type': 'text_delta', 'delta': err_resp.message})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'model': err_resp.model, 'execution_time_ms': err_resp.execution_time_ms, 'is_error': True})}\n\n"


llm_service = LLMService()

