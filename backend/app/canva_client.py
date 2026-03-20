"""Canva MCP client — uses official remote MCP server via mcp-remote."""

import json
import socket
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class CanvaMCPClient:
    """Client for interacting with the official Canva MCP server."""

    def __init__(
        self,
        url: str = "https://mcp.canva.com/mcp",
        command: str = "npx",
        package: str = "mcp-remote",
    ) -> None:
        if not url:
            raise RuntimeError("Canva MCP URL is missing")
        self.url = url
        self.command = command
        self.package = package
        self._tools_cache = None

    @staticmethod
    def _pick_callback_port() -> int:
        """Pick an available localhost port for OAuth callback."""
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
            "--host",
            "127.0.0.1",
            "--auth-timeout",
            "180",
        ]

        return StdioServerParameters(
            command=self.command,
            args=args,
            env={},
        )

    async def list_tools_async(self):
        """Return list of available Canva MCP tools."""
        if self._tools_cache is not None:
            return self._tools_cache
        self._tools_cache = await self._fetch_tools()
        return self._tools_cache

    async def _fetch_tools(self):
        """Fetch tool definitions from the Canva MCP server."""
        server_params = self._server_params()
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_response = await session.list_tools()
                return tools_response.tools

    async def call_tool_async(self, tool: str, arguments: dict[str, Any]) -> Any:
        """Call a Canva MCP tool and return the result."""
        server_params = self._server_params()
        try:
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool, arguments=arguments)
                    return self._format_tool_result(result)
        except Exception as exc:
            raise RuntimeError(f"Canva MCP tool call failed for {tool}: {exc}") from exc

    def _format_tool_result(self, result: Any) -> str:
        """Format the MCP tool result into a readable string."""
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
                obj = json.loads(joined)
                return json.dumps(obj, indent=2)
            except Exception:
                return joined
        except Exception:
            return str(result)
