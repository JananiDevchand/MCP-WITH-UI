"""Unified MCP Server Manager — Figma + Amplitude + Canva + Hex + Box + Asana + Monday."""

from typing import Any

from app.config import settings
from app import storage
from app.figma_client import FigmaMCPClient
from app.amplitude_client import AmplitudeMCPClient
from app.canva_client import CanvaMCPClient
from app.hex_client import HexMCPClient
from app.box_client import BoxMCPClient
from app.asana_client import AsanaMCPClient
from app.monday_client import MondayMCPClient



# ── Server metadata ──────────────────────────────────────────────────────────
SERVER_REGISTRY = {
    "figma": {
        "name": "Figma",
        "description": "Designs, components & design tokens",
        "connect_label": "Sign in",
    },
    "amplitude": {
        "name": "Amplitude",
        "description": "Product analytics, events, funnels and cohorts",
        "connect_label": "Connect",
    },
    "canva": {
        "name": "Canva",
        "description": "Design templates, assets, and brand management",
        "connect_label": "Sign in",
    },
    "hex": {
        "name": "Hex",
        "description": "Projects, threads, and analytics workflows",
        "connect_label": "Connect",
    },
    "box": {
        "name": "Box",
        "description": "Files, folders, and enterprise content workflows",
        "connect_label": "Sign in",
    },
    "asana": {
        "name": "Asana",
        "description": "Project management, tasks, teams, and timelines",
        "connect_label": "Connect",
    },
    "monday": {
        "name": "Monday.com",
        "description": "Work OS, project tracking, automation, and workflows",
        "connect_label": "Connect",
    },

}


# ── Runtime state ────────────────────────────────────────────────────────────
_tools_cache: dict[str, list] = {}
_connected: dict[str, bool] = {}
_connecting: dict[str, bool] = {}

# Figma client (uses OAuth token, direct stdio to avoid PORT conflicts)
_figma_client: FigmaMCPClient | None = None

# Amplitude client (uses official remote MCP server + OAuth)
_amplitude_client: AmplitudeMCPClient | None = None

# Canva client (uses official remote MCP server + OAuth)
_canva_client: CanvaMCPClient | None = None

# Hex client (uses official remote MCP server + OAuth)
_hex_client: HexMCPClient | None = None

# Box client (uses OAuth token + HTTP/JSON-RPC)
_box_client: BoxMCPClient | None = None

# Asana client (uses official remote MCP server + OAuth)
_asana_client: AsanaMCPClient | None = None

# Monday.com client (uses official remote MCP server + OAuth)
_monday_client: MondayMCPClient | None = None



# Runtime tokens (OAuth for all providers)
_tokens: dict[str, str | None] = {
    "figma": None,
    "canva": None,
    "hex": None,
    "box": None,
    "asana": None,
    "monday": None,

}


def set_token(provider: str, token: str | None):
    """Store (or clear) an OAuth token for a provider."""
    _tokens[provider] = token


def get_token(provider: str) -> str | None:
    """Get the stored OAuth token for a provider."""
    return _tokens.get(provider)


# ── Connection management ────────────────────────────────────────────────────
async def connect_server(server_id: str) -> dict[str, Any]:
    """Connect to an MCP server. Returns status dict."""
    global _figma_client, _amplitude_client, _canva_client, _hex_client, _box_client, _asana_client, _monday_client
    
    if server_id not in SERVER_REGISTRY:
        return {"success": False, "error": f"Unknown server: {server_id}"}

    if _connected.get(server_id):
        tool_count = len(_tools_cache.get(server_id, []))
        return {"success": True, "message": "Already connected", "tools": tool_count}

    if _connecting.get(server_id):
        return {"success": False, "connecting": True, "message": "Connection in progress…"}

    # Pre-flight checks
    if server_id == "figma":
        if not _tokens.get("figma"):
            return {
                "success": False,
                "needs_auth": True,
                "auth_url": "/auth/figma/login",
            }

        _connecting[server_id] = True
        try:
            _figma_client = FigmaMCPClient(_tokens.get("figma", ""))
            tools = await _figma_client.list_tools_async()
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Figma — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            print(f"[MCP] Failed to connect Figma: {exc}")
            return {"success": False, "error": str(exc)}

    if server_id == "amplitude":
        mcp_url = settings.AMPLITUDE_MCP_URL.strip()
        if not mcp_url:
            return {
                "success": False,
                "error": "AMPLITUDE_MCP_URL is not set in .env",
            }

        _connecting[server_id] = True
        try:
            _amplitude_client = AmplitudeMCPClient(
                url=mcp_url,
                command=settings.AMPLITUDE_MCP_COMMAND,
                package=settings.AMPLITUDE_MCP_PACKAGE,
            )
            tools = await _amplitude_client.list_tools_async()
            if not tools:
                _connecting[server_id] = False
                _connected[server_id] = False
                _amplitude_client = None
                return {
                    "success": False,
                    "error": (
                        "Amplitude MCP started but returned no tools. "
                        "Check AMPLITUDE_MCP_URL, AMPLITUDE_MCP_PACKAGE, and OAuth authentication."
                    ),
                }
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Amplitude — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            print(f"[MCP] Failed to connect Amplitude: {exc}")
            return {"success": False, "error": str(exc)}

    if server_id == "canva":
        _connecting[server_id] = True
        try:
            _canva_client = CanvaMCPClient(
                url=settings.CANVA_MCP_URL,
                command=settings.CANVA_MCP_COMMAND,
                package=settings.CANVA_MCP_PACKAGE,
            )
            tools = await _canva_client.list_tools_async()
            if not tools:
                _connecting[server_id] = False
                _connected[server_id] = False
                _canva_client = None
                return {
                    "success": False,
                    "error": (
                        "Canva MCP started but returned no tools. "
                        "Complete OAuth in the browser window and try connect again."
                    ),
                }
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Canva — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            _canva_client = None
            print(f"[MCP] Failed to connect Canva: {exc}")
            return {"success": False, "error": str(exc)}

    if server_id == "hex":
        mcp_url = settings.HEX_MCP_URL.strip()
        if not mcp_url:
            return {
                "success": False,
                "error": "HEX_MCP_URL is not set in .env",
            }

        _connecting[server_id] = True
        try:
            _hex_client = HexMCPClient(
                url=mcp_url,
                command=settings.HEX_MCP_COMMAND,
                package=settings.HEX_MCP_PACKAGE,
            )
            tools = await _hex_client.list_tools_async()
            if not tools:
                _connecting[server_id] = False
                _connected[server_id] = False
                _hex_client = None
                return {
                    "success": False,
                    "error": (
                        "Hex MCP started but returned no tools. "
                        "Complete OAuth in the browser window and try connect again."
                    ),
                }
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Hex — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            _hex_client = None
            print(f"[MCP] Failed to connect Hex: {exc}")
            return {"success": False, "error": str(exc)}

    if server_id == "box":
        if not _tokens.get("box"):
            return {
                "success": False,
                "needs_auth": True,
                "auth_url": "/auth/box/login",
            }

        mcp_url = settings.BOX_MCP_URL.strip()
        if not mcp_url:
            return {
                "success": False,
                "error": "BOX_MCP_URL is not set in .env",
            }

        _connecting[server_id] = True
        try:
            _box_client = BoxMCPClient(
                token=_tokens.get("box", ""),
                url=mcp_url,
            )
            tools = await _box_client.list_tools_async()
            if not tools:
                _connecting[server_id] = False
                _connected[server_id] = False
                _box_client = None
                return {
                    "success": False,
                    "error": (
                        "Box MCP started but returned no tools. "
                        "Check OAuth permissions and BOX_MCP_URL."
                    ),
                }
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Box — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            _box_client = None
            error_text = str(exc)
            print(f"[MCP] Failed to connect Box: {error_text}")

            # Box token may be expired/revoked. Trigger OAuth flow again.
            if "401" in error_text or "Unauthorized" in error_text or "invalid_token" in error_text:
                _tokens["box"] = None
                storage.clear_tokens("box")
                return {
                    "success": False,
                    "needs_auth": True,
                    "auth_url": "/auth/box/login",
                    "error": "Box session expired. Please sign in again.",
                }

            return {"success": False, "error": error_text}

    if server_id == "asana":
        mcp_url = settings.ASANA_MCP_URL.strip()
        if not mcp_url:
            return {
                "success": False,
                "error": "ASANA_MCP_URL is not set in .env",
            }

        _connecting[server_id] = True
        try:
            _asana_client = AsanaMCPClient(
                url=mcp_url,
                command=settings.ASANA_MCP_COMMAND,
                package=settings.ASANA_MCP_PACKAGE,
            )
            tools = await _asana_client.list_tools_async()
            if not tools:
                _connecting[server_id] = False
                _connected[server_id] = False
                _asana_client = None
                return {
                    "success": False,
                    "error": (
                        "Asana MCP started but returned no tools. "
                        "Complete OAuth in the browser window and try connect again."
                    ),
                }
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Asana — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            _asana_client = None
            print(f"[MCP] Failed to connect Asana: {exc}")
            return {"success": False, "error": str(exc)}

    if server_id == "monday":
        mcp_url = settings.MONDAY_MCP_URL.strip()
        if not mcp_url:
            return {
                "success": False,
                "error": "MONDAY_MCP_URL is not set in .env",
            }
        
        # Monday requires OAuth token for authentication
        if not _tokens.get("monday"):
            return {
                "success": False,
                "needs_auth": True,
                "auth_url": "/auth/monday/login",
            }

        _connecting[server_id] = True
        try:
            _monday_client = MondayMCPClient(
                url=mcp_url,
                command=settings.MONDAY_MCP_COMMAND,
                package=settings.MONDAY_MCP_PACKAGE,
                access_token=_tokens.get("monday", ""),
                api_version=settings.MONDAY_API_VERSION,
            )
            tools = await _monday_client.list_tools_async()
            if not tools:
                _connecting[server_id] = False
                _connected[server_id] = False
                _monday_client = None
                return {
                    "success": False,
                    "error": (
                        "Monday.com MCP started but returned no tools. "
                        "Re-authenticate at /auth/monday/login and try again."
                    ),
                }
            _tools_cache[server_id] = tools
            _connected[server_id] = True
            _connecting[server_id] = False
            print(f"[MCP] Connected to Monday.com — {len(tools)} tools available")
            return {
                "success": True,
                "tools": len(tools),
                "message": f"Connected to {SERVER_REGISTRY[server_id]['name']}",
            }
        except RuntimeError as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            _monday_client = None
            return {"success": False, "error": str(exc)}
        except Exception as exc:
            _connecting[server_id] = False
            _connected[server_id] = False
            _monday_client = None
            print(f"[MCP] Failed to connect Monday.com: {exc}")
            return {"success": False, "error": str(exc)}
            print(f"[MCP] Failed to connect Monday.com: {exc}")
            return {"success": False, "error": str(exc)}

    return {"success": False, "error": f"Unknown server: {server_id}"}


async def disconnect_server(server_id: str) -> dict[str, Any]:
    """Disconnect from an MCP server."""
    global _figma_client, _amplitude_client, _canva_client, _hex_client, _box_client, _asana_client, _monday_client
    
    if server_id == "figma":
        _figma_client = None
    if server_id == "amplitude":
        _amplitude_client = None
    if server_id == "canva":
        _canva_client = None
    if server_id == "hex":
        _hex_client = None
    if server_id == "box":
        _box_client = None
    if server_id == "asana":
        if _asana_client:
            await _asana_client.close()
        _asana_client = None
    if server_id == "monday":
        if _monday_client:
            await _monday_client.close()
        _monday_client = None
    
    _connected[server_id] = False
    _connecting[server_id] = False
    _tools_cache.pop(server_id, None)
    return {"success": True, "message": f"Disconnected from {server_id}"}


def is_connected(server_id: str) -> bool:
    return _connected.get(server_id, False)


def is_connecting(server_id: str) -> bool:
    return _connecting.get(server_id, False)


async def list_tools(server_id: str) -> list:
    """List tools for a connected server."""
    if server_id in _tools_cache:
        return _tools_cache[server_id]
    if not is_connected(server_id):
        return []
    
    if server_id == "figma":
        if not _figma_client:
            return []
        tools = await _figma_client.list_tools_async()
        _tools_cache[server_id] = tools
        return tools

    if server_id == "amplitude":
        if not _amplitude_client:
            return []
        tools = await _amplitude_client.list_tools_async()
        _tools_cache[server_id] = tools
        return tools

    if server_id == "canva":
        if not _canva_client:
            return []
        tools = await _canva_client.list_tools_async()
        _tools_cache[server_id] = tools
        return tools

    if server_id == "hex":
        if not _hex_client:
            return []
        tools = await _hex_client.list_tools_async()
        _tools_cache[server_id] = tools
        return tools

    if server_id == "box":
        if not _box_client:
            return []
        tools = await _box_client.list_tools_async()
        _tools_cache[server_id] = tools
        return tools

    if server_id == "asana":
        if not _asana_client:
            return []
        tools = await _asana_client.list_tools_async()
        _tools_cache[server_id] = tools
        return tools
    
    return []


async def call_tool(server_id: str, tool_name: str, args: dict) -> Any:
    """Call a tool on a connected MCP server."""
    if not is_connected(server_id):
        raise RuntimeError(f"{SERVER_REGISTRY.get(server_id, {}).get('name', server_id)} is not connected")
    
    if server_id == "figma":
        if not _figma_client:
            raise RuntimeError("Figma client not initialized")
        return await _figma_client.call_tool_async(tool_name, args)

    if server_id == "amplitude":
        if not _amplitude_client:
            raise RuntimeError("Amplitude client not initialized")
        return await _amplitude_client.call_tool_async(tool_name, args)

    if server_id == "canva":
        if not _canva_client:
            raise RuntimeError("Canva client not initialized")
        return await _canva_client.call_tool_async(tool_name, args)

    if server_id == "hex":
        if not _hex_client:
            raise RuntimeError("Hex client not initialized")
        return await _hex_client.call_tool_async(tool_name, args)

    if server_id == "box":
        if not _box_client:
            raise RuntimeError("Box client not initialized")
        return await _box_client.call_tool_async(tool_name, args)

    if server_id == "asana":
        if not _asana_client:
            raise RuntimeError("Asana client not initialized")
        return await _asana_client.call_tool_async(tool_name, args)
    
    raise RuntimeError(f"Unknown server: {server_id}")


async def get_all_connected_tools() -> list[dict]:
    """Get all tools from all connected servers.
    
    Returns a list of dicts:
    [
        {"server": "figma", "tool": <tool_object>},
        ...
    ]
    """
    all_tools = []
    for server_id in SERVER_REGISTRY:
        if is_connected(server_id):
            tools = await list_tools(server_id)
            for tool in tools:
                all_tools.append({
                    "server": server_id,
                    "tool": tool,
                })
    return all_tools


def get_all_server_status() -> dict[str, Any]:
    """Return clean status of every registered server."""
    result = {}
    for sid, meta in SERVER_REGISTRY.items():
        result[sid] = {
            "id": sid,
            "name": meta["name"],
            "description": meta["description"],
            "connect_label": meta.get("connect_label", "Connect"),
            "connected": is_connected(sid),
            "connecting": is_connecting(sid),
            "toolCount": len(_tools_cache.get(sid, [])),
        }
    return result


async def cleanup_all():
    """Cleanup all MCP connections on shutdown."""
    global _figma_client, _amplitude_client, _canva_client, _hex_client, _box_client, _asana_client, _monday_client
    _figma_client = None
    _amplitude_client = None
    _canva_client = None
    _hex_client = None
    _box_client = None
    if _asana_client:
        await _asana_client.close()
    _asana_client = None
    if _monday_client:
        await _monday_client.close()
    _monday_client = None
    _connected.clear()
    _connecting.clear()
    _tools_cache.clear()
