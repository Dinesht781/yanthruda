"""
Configuration management for Yanthruda Backend
"""

import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

# Load .env if present
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    APP_NAME: str = "Yanthruda AI Chat"
    APP_VERSION: str = "1.0.0"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False

    # LLM Settings
    GEMINI_API_KEY: str = ""
    DEFAULT_MODEL: str = "gemini-3.7-flash"

    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    STATIC_DIR: Path = BASE_DIR / "static"
    MCP_SERVER_SCRIPT: Path = BASE_DIR / "mcp_server" / "server.py"

    # Settings config with YANTHRUDA_ prefix support or direct init
    model_config = SettingsConfigDict(
        env_file=str(env_path),
        env_file_encoding="utf-8",
        extra="ignore",
        env_prefix="YANTHRUDA_",
    )

    def __init__(self, **kwargs):
        # Override with direct environment values safely if present
        if "GEMINI_API_KEY" in os.environ and "GEMINI_API_KEY" not in kwargs:
            kwargs["GEMINI_API_KEY"] = os.environ.get("GEMINI_API_KEY", "")
        if "DEFAULT_MODEL" in os.environ and "DEFAULT_MODEL" not in kwargs:
            kwargs["DEFAULT_MODEL"] = os.environ.get("DEFAULT_MODEL", "gemini-3.7-flash")
        if "PORT" in os.environ and "PORT" not in kwargs:
            try:
                kwargs["PORT"] = int(os.environ.get("PORT", "8000"))
            except ValueError:
                kwargs["PORT"] = 8000
        if "YANTHRUDA_DEBUG" in os.environ:
            kwargs["DEBUG"] = os.environ.get("YANTHRUDA_DEBUG", "").lower() in ("true", "1", "yes")

        super().__init__(**kwargs)


settings = Settings()

