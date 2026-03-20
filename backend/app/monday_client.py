"""Monday.com MCP client — uses mcp.monday.com with Bearer token header."""

import json
import os
import socket
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MondayMCPClient:
    """
    Client for the official Monday.com hosted MCP server.

    Monday.com MCP URL: https://mcp.monday.com/mcp
    Auth: OAuth access token passed as Authorization header via mcp-remote
    API version: passed as Api-Version header

    ✅ Token comes from your auth.py OAuth flow — NOT from mcp-remote browser popup.
    """

    def __init__(
        self,
        url: str = "https://mcp.monday.com/mcp",
        command: str = "npx",
        package: str = "mcp-remote",
        access_token: str = "",
        api_version: str = "2025-07",
    ) -> None:
        if not url:
            raise RuntimeError("Monday.com MCP URL is missing")
        if not access_token:
            raise RuntimeError(
                "Monday.com requires an OAuth access_token. "
                "Complete OAuth at /auth/monday/login first."
            )
        self.url = url
        self.command = command
        self.package = package
        self.access_token = access_token
        self.api_version = api_version
        self._tools_cache = None

    @staticmethod
    def _pick_callback_port() -> int:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            return sock.getsockname()[1]

    def _server_params(self) -> StdioServerParameters:
        callback_port = str(self._pick_callback_port())

        args = [
            "-y",
            self.package,
            self.url,
            callback_port,
            "--host", "127.0.0.1",
            "--auth-timeout", "180",

            # ✅ Pass OAuth token as Authorization header
            "--header", f"Authorization:Bearer {self.access_token}",

            # ✅ Pass API version header
            "--header", f"Api-Version:{self.api_version}",
        ]

        return StdioServerParameters(
            command=self.command,
            args=args,
            env={
                # Also expose via env as fallback
                "AUTH_HEADER":  f"Bearer {self.access_token}",
                "API_VERSION":  self.api_version,
                "PATH":         os.environ.get("PATH", ""),
                "HOME":         os.environ.get("HOME", ""),
            },
        )

    async def list_tools_async(self):
        if self._tools_cache is not None:
            return self._tools_cache
        self._tools_cache = await self._fetch_tools()
        return self._tools_cache

    async def _fetch_tools(self):
        server_params = self._server_params()
        try:
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools_response = await session.list_tools()
                    return tools_response.tools
        except Exception as exc:
            print(f"[Monday] Failed to fetch tools: {exc}")
            return []

    async def call_tool_async(self, tool: str, arguments: dict[str, Any]) -> Any:
        server_params = self._server_params()
        try:
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool, arguments=arguments)
                    return self._format_tool_result(result)
        except Exception as exc:
            raise RuntimeError(
                f"Monday.com MCP tool call failed for '{tool}': {exc}"
            ) from exc

    def _format_tool_result(self, result: Any) -> str:
        try:
            structured = getattr(result, "structuredContent", None)
            if structured:
                return json.dumps(structured, indent=2)
            content = getattr(result, "content", None) or []
            parts: list[str] = []
            for block in content:
                text = getattr(block, "text", None)
                if isinstance(text, str):
                    parts.append(text)
                else:
                    parts.append(str(block))
            if not parts:
                return "{}"
            joined = "\n".join(parts)
            try:
                return json.dumps(json.loads(joined), indent=2)
            except Exception:
                return joined
        except Exception:
            return str(result)

    async def close(self):
        """Close any persistent connection."""
        pass


        if not parts:
            return "{}"
        return "\n".join(parts)
