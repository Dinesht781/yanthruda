"""
Main FastAPI Application Entrypoint for Yanthruda
"""

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.app.config import settings
from backend.app.api.routes import router as api_router
from backend.app.mcp_client import mcp_client

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("yanthruda.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - warms up MCP server and cleans up resources."""
    logger.info("Initializing Yanthruda Chat Application...")
    logger.info("Connecting to MCP Server and discovering tools...")
    try:
        tools = await mcp_client.list_tools()
        logger.info(f"Successfully loaded {len(tools)} MCP tools: {[t.name for t in tools]}")
    except Exception as e:
        logger.warning(f"Initial MCP discovery encountered warning: {e}")

    yield

    logger.info("Shutting down Yanthruda Chat Application...")


# Initialize FastAPI
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="End-to-End Chat Application with LLM and Model Context Protocol (MCP) Integration",
    lifespan=lifespan
)

# Enable CORS for Vite frontend / external clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routes
app.include_router(api_router)

# Mount Static Files / React SPA
static_path = settings.STATIC_DIR
if static_path.exists():
    app.mount("/static", StaticFiles(directory=str(static_path)), name="static")

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        from fastapi.responses import Response
        # Clean SVG robot/sparkle favicon
        svg_favicon = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="20" fill="#10b981"/><text x="50" y="70" font-size="60" text-anchor="middle" fill="white" font-family="sans-serif" font-weight="bold">Y</text></svg>"""
        return Response(content=svg_favicon, media_type="image/svg+xml")

    @app.get("/")
    async def serve_index():
        index_file = static_path / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return {"message": "Welcome to Yanthruda API. Static frontend index.html not found."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )

