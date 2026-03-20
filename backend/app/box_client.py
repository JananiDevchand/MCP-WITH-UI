"""Box MCP client — uses HTTP/JSON-RPC with OAuth bearer token."""

import json
from typing import Any

import httpx


class BoxMCPClient:
    """Client for interacting with a Box MCP server via HTTP/JSON-RPC."""

    def __init__(self, token: str, url: str) -> None:
        if not token:
            raise RuntimeError("Box OAuth token is missing")
        if not url:
            raise RuntimeError("Box MCP URL is missing")
        self.token = token
        self.url = url
        self._initialized = False
        self._session_id: str | None = None
        self._request_id = 0

    def _next_request_id(self) -> int:
        self._request_id += 1
        return self._request_id

    async def _ensure_initialized(self) -> None:
        if self._initialized:
            return
        response = await self._send_json_rpc(
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "clientInfo": {"name": "unified-mcp-client", "version": "1.0.0"},
                "capabilities": {},
            },
        )
        self._session_id = response.get("_mcp_session_id")
        self._initialized = True

    async def list_tools_async(self) -> list:
        """Return list of available Box MCP tools."""
        await self._ensure_initialized()
        response = await self._send_json_rpc("tools/list", {})
        return response.get("result", {}).get("tools", [])

    async def call_tool_async(self, tool: str, arguments: dict[str, Any]) -> Any:
        """Call a Box MCP tool and return formatted result text."""
        await self._ensure_initialized()
        result = await self._send_json_rpc(
            "tools/call",
            {"name": tool, "arguments": arguments or {}},
        )
        return self._format_tool_result(result)

    async def _send_json_rpc(self, method: str, params: dict | None = None) -> dict:
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        payload = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": method,
            "params": params or {},
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(self.url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict) and data.get("error"):
                raise RuntimeError(f"Box MCP JSON-RPC error: {data.get('error')}")
            if isinstance(data, dict):
                session_id = response.headers.get("Mcp-Session-Id")
                if session_id:
                    data["_mcp_session_id"] = session_id
            return data

    def _format_tool_result(self, result: Any) -> str:
        result_data = result.get("result", result)
        if isinstance(result_data, str):
            return result_data
        if isinstance(result_data, dict):
            return json.dumps(result_data, indent=2)
        return json.dumps(result, indent=2)
