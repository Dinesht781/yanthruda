# Yanthruda 🤖 - Full-Stack AI Chat with FastMCP Tools

**Yanthruda** is an end-to-end AI chat application featuring a **FastAPI** backend, a modern **React** frontend, and integrated **Model Context Protocol (MCP)** server tools.

When a user asks a question, the application routes the prompt to an LLM (powered by **Google Gemini 3.7 Flash** / configurable models), dynamically coordinates function-calling with the MCP server, and delivers real-time streaming answers with collapsible tool execution badges.

---

## 🌟 Key Features

- **Model Context Protocol (MCP) Server**: Built with Python `FastMCP`, exposing tools for:
  - 🔢 `calculate_expression`: Safe AST arithmetic evaluation (+, -, *, /, sqrt, sin, cos, round, etc.).
  - ⛅ `get_weather`: Live multi-city weather conditions, temperature, humidity, wind, and 3-day forecasts.
  - 🌐 `fetch_web_content`: Real-time web page text extraction and cleaning.
  - 📝 `save_note` & `search_notes`: Persistent local note management and keyword search.
  - 🕒 `get_system_time`: System time, ISO timestamp, and date metadata.
- **FastAPI Backend**:
  - Full async architecture with stdio MCP host client (`mcp.ClientSession`).
  - Server-Sent Events (SSE) `/api/chat/stream` for real-time token and tool event streaming.
  - Automatic tool discovery and translation into LLM function-calling declarations.
  - Built-in Smart MCP Engine fallback mode when running without an external API key.
- **Dual-Mode React Frontend**:
  - **Embedded React 18 SPA**: Zero-install standalone dashboard served directly by FastAPI at `http://localhost:8000`.
  - **Modular Vite + React Project**: Full source code in `frontend/` with Tailwind CSS, Lucide icons, and Markdown rendering.
  - Collapsible **MCP Tool Badges** displaying parameters, duration, and raw output.
  - Interactive **Tools Drawer** and **Settings Modal** to configure API keys and models on the fly.

---

## 🏛️ Architecture Overview

```mermaid
graph TD
    User([User]) <-->|Chat & Prompts| UI["React 18 Frontend\n(Tailwind CSS + Markdown)"]
    UI <-->|SSE Streaming / REST API| FastAPI["FastAPI Backend\n(main.py / routes.py)"]
    FastAPI <-->|Function Calling Protocol| LLM["LLM Service\n(Gemini 3.7 Flash)"]
    FastAPI <-->|stdio JSON-RPC| MCPClient["MCP Host Client\n(mcp.ClientSession)"]
    MCPClient <-->|Tool Execution| MCPServer["FastMCP Server\n(mcp_server/server.py)"]
    MCPServer --- Tools["Tools:\n- Calculator\n- Weather\n- Web Content\n- Notes Storage\n- System Time"]
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- Python 3.10+ installed.

### 2. Virtual Environment & Dependencies
A virtual environment `venv` is configured in the root directory:
```powershell
cd C:\projects\yanthruda
# Activate virtual environment
.\venv\Scripts\Activate.ps1
# (Optional) Verify or install dependencies
pip install -r backend/requirements.txt
```

### 3. (Optional) Configure Gemini API Key
Create or edit `backend/.env`:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
DEFAULT_MODEL=gemini-3.7-flash
PORT=8000
```
> *Note: If no API key is provided, Yanthruda automatically activates its built-in Smart MCP Engine to parse intents and run real MCP tools!*

### 4. Run the Application
You can start the app in any of the following ways:

**Option A (Using launcher script):**
```powershell
.\start.bat
```

**Option B (Using Python directly):**
```powershell
.\venv\Scripts\Activate.ps1
python run.py
```
Open **[http://localhost:8000](http://localhost:8000)** in your browser!

---

## 💻 Standalone Vite Frontend (Optional)

If you have Node.js installed and wish to run the Vite dev server separately:

```powershell
cd C:\projects\yanthruda\frontend
npm install
npm run dev
```
The Vite dev server will run on `http://localhost:3000` and automatically proxy API requests to `http://localhost:8000`.

---

## 📂 Project Structure

```
yanthruda/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py              # Configuration & environment variables
│   │   ├── models.py              # Pydantic schemas (ChatRequest, ToolCallInfo, etc.)
│   │   ├── mcp_client.py          # MCP Host Client (stdio JSON-RPC session manager)
│   │   ├── llm_service.py         # LLM service (Gemini 3.7 Flash + Tool Calling loop)
│   │   └── api/
│   │       ├── __init__.py
│   │       └── routes.py          # API Endpoints (/api/chat, /api/tools, /api/health)
│   ├── mcp_server/
│   │   ├── __init__.py
│   │   └── server.py              # Standalone FastMCP Server with tools
│   ├── static/
│   │   └── index.html             # Embedded React 18 SPA served by FastAPI
│   ├── data/                      # Persistent storage (notes.json)
│   ├── tests/                     # Unit & integration tests
│   │   ├── test_mcp_server.py
│   │   └── test_api.py
│   ├── requirements.txt
│   ├── .env.example
│   └── main.py                    # FastAPI entry point
├── frontend/                      # Standalone Vite + React codebase
│   ├── src/
│   │   ├── components/            # Header, MessageItem, ToolCallBadge, ToolsDrawer, etc.
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
├── run.py                         # One-click launcher script
└── README.md
```

---

## 🛠️ Adding Custom MCP Tools

To add a new tool, simply define it with the `@mcp.tool()` decorator in `backend/mcp_server/server.py`:

```python
@mcp.tool()
def convert_currency(amount: float, from_curr: str, to_curr: str) -> str:
    """Converts money between standard currencies."""
    # Your tool logic here
    return json.dumps({"converted": amount * 1.08, "status": "success"})
```

The FastAPI backend automatically discovers the new tool, exposes its schema to Gemini, and renders it in the UI tools panel!

---

## 🧪 Running Tests

Execute the automated test suite with pytest:

```powershell
python -m pytest backend/tests -v
```

