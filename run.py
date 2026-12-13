"""
Quick Launch Script for Yanthruda
Starts the FastAPI Backend and Serves the Full-Stack MCP Chat Application
"""

import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))


def main():
    print("=" * 65)
    print(" 🚀 Starting Yanthruda AI Chat Application with MCP Tools")
    print("=" * 65)

    # Check / create .env
    env_file = PROJECT_ROOT / "backend" / ".env"
    example_env = PROJECT_ROOT / "backend" / ".env.example"
    if not env_file.exists() and example_env.exists():
        print("ℹ️  Creating backend/.env from .env.example...")
        env_file.write_text(example_env.read_text())

    # Import uvicorn & app
    try:
        import uvicorn
        from backend.app.config import settings

        print(f"📡 Serving backend & React SPA on: http://localhost:{settings.PORT}")
        print(f"🛠️  Model Context Protocol (MCP) Server: backend/mcp_server/server.py")
        print(f"🤖 Default LLM Model: {settings.DEFAULT_MODEL}")
        print("-" * 65)
        print("💡 Open http://localhost:8000 in your browser to start chatting!")
        print("=" * 65)

        uvicorn.run(
            "backend.main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.DEBUG
        )
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("Please run: pip install -r backend/requirements.txt")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n🛑 Yanthruda server stopped.")


if __name__ == "__main__":
    main()

