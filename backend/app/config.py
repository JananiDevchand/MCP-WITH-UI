"""Unified MCP Platform — Configuration."""

import os
from pathlib import Path
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).parent.parent
load_dotenv(dotenv_path=BACKEND_DIR / ".env", override=True)


class Settings:
    OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

    # Figma OAuth
    FIGMA_CLIENT_ID: str = os.environ.get("FIGMA_CLIENT_ID", "")
    FIGMA_CLIENT_SECRET: str = os.environ.get("FIGMA_CLIENT_SECRET", "")

    # Amplitude MCP (official remote server + OAuth)
    AMPLITUDE_MCP_URL: str = os.environ.get("AMPLITUDE_MCP_URL", "https://mcp.amplitude.com/mcp")
    AMPLITUDE_MCP_COMMAND: str = os.environ.get("AMPLITUDE_MCP_COMMAND", "npx")
    AMPLITUDE_MCP_PACKAGE: str = os.environ.get("AMPLITUDE_MCP_PACKAGE", "mcp-remote")

    # Canva MCP (official remote server + OAuth handled by mcp-remote)
    CANVA_MCP_URL: str = os.environ.get("CANVA_MCP_URL", "https://mcp.canva.com/mcp")
    CANVA_MCP_COMMAND: str = os.environ.get("CANVA_MCP_COMMAND", "npx")
    CANVA_MCP_PACKAGE: str = os.environ.get("CANVA_MCP_PACKAGE", "mcp-remote")

    # Hex MCP (official remote server + OAuth)
    HEX_MCP_URL: str = os.environ.get("HEX_MCP_URL", "https://app.hex.tech/mcp")
    HEX_MCP_COMMAND: str = os.environ.get("HEX_MCP_COMMAND", "npx")
    HEX_MCP_PACKAGE: str = os.environ.get("HEX_MCP_PACKAGE", "mcp-remote")

    # Box OAuth + MCP
    BOX_CLIENT_ID: str = os.environ.get("BOX_CLIENT_ID", "")
    BOX_CLIENT_SECRET: str = os.environ.get("BOX_CLIENT_SECRET", "")
    BOX_AUTH_URL: str = os.environ.get("BOX_AUTH_URL", "https://account.box.com/api/oauth2/authorize")
    BOX_TOKEN_URL: str = os.environ.get("BOX_TOKEN_URL", "https://api.box.com/oauth2/token")
    BOX_MCP_URL: str = os.environ.get("BOX_MCP_URL", "https://mcp.box.com")
    BOX_REDIRECT_URI: str = os.environ.get("BOX_REDIRECT_URI", "http://127.0.0.1:8000/auth/box/callback")
    BOX_SCOPES: str = os.environ.get("BOX_SCOPES", "root_readwrite")

    # Asana MCP (remote server + OAuth handled by mcp-remote)
    ASANA_MCP_URL: str = os.environ.get("ASANA_MCP_URL", "https://mcp.asana.com/mcp")
    ASANA_MCP_COMMAND: str = os.environ.get("ASANA_MCP_COMMAND", "npx")
    ASANA_MCP_PACKAGE: str = os.environ.get("ASANA_MCP_PACKAGE", "mcp-remote")

    # Monday.com MCP (remote server + OAuth with token passed as Authorization header)
    MONDAY_MCP_URL: str = os.environ.get("MONDAY_MCP_URL", "https://mcp.monday.com/mcp")
    MONDAY_MCP_COMMAND: str = os.environ.get("MONDAY_MCP_COMMAND", "npx")
    MONDAY_MCP_PACKAGE: str = os.environ.get("MONDAY_MCP_PACKAGE", "mcp-remote")
    MONDAY_API_VERSION: str = os.environ.get("MONDAY_API_VERSION", "2025-07")
    
    # Monday OAuth (token passed as Authorization header to mcp-remote)
    MONDAY_CLIENT_ID: str = os.environ.get("MONDAY_CLIENT_ID", "")
    MONDAY_CLIENT_SECRET: str = os.environ.get("MONDAY_CLIENT_SECRET", "")
    MONDAY_AUTH_URL: str = os.environ.get("MONDAY_AUTH_URL", "https://auth.monday.com/oauth2/authorize")
    MONDAY_TOKEN_URL: str = os.environ.get("MONDAY_TOKEN_URL", "https://auth.monday.com/oauth2/token")
    MONDAY_REDIRECT_URI: str = os.environ.get("MONDAY_REDIRECT_URI", "http://127.0.0.1:8000/auth/monday/callback")
    MONDAY_SCOPES: str = os.environ.get("MONDAY_SCOPES", "")

    # App
    FRONTEND_URL: str = os.environ.get("FRONTEND_URL", "http://localhost:5173")
    BACKEND_PORT: int = int(os.environ.get("PORT", "8000"))


settings = Settings()
