"""Unified MCP Platform — FastAPI application."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app import mcp_manager, storage, auth, chat
from app.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    # Restore latest saved tokens so dev reloads do not break OAuth flows.
    mcp_manager.set_token("figma", storage.get_latest_token("figma"))
    mcp_manager.set_token("canva", storage.get_latest_token("canva"))
    mcp_manager.set_token("hex", storage.get_latest_token("hex"))
    mcp_manager.set_token("box", storage.get_latest_token("box"))
    mcp_manager.set_token("asana", storage.get_latest_token("asana"))
    mcp_manager.set_token("monday", storage.get_latest_token("monday"))
    print("[BOOT] Session started — restored latest OAuth tokens from storage")
    yield
    # On shutdown: clean up all MCP connections
    await mcp_manager.cleanup_all()


app = FastAPI(title="Unified MCP Platform", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
app.include_router(auth.router, tags=["Auth"])
app.include_router(chat.router, tags=["Chat"])


# ── Core endpoints ───────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return {"message": "Unified MCP Platform is running."}


@app.get("/health")
async def health():
    return {"status": "ok"}


# ── Server management ────────────────────────────────────────────────────────
@app.get("/api/servers")
async def list_servers():
    """Return status of all MCP servers."""
    return mcp_manager.get_all_server_status()


@app.post("/api/servers/{server_id}/connect")
async def connect_server(server_id: str):
    """Connect to a specific MCP server."""
    result = await mcp_manager.connect_server(server_id)
    return result


@app.post("/api/servers/{server_id}/disconnect")
async def disconnect_server(server_id: str):
    """Disconnect from a specific MCP server."""
    result = await mcp_manager.disconnect_server(server_id)
    return result


@app.get("/api/servers/{server_id}/tools")
async def list_tools(server_id: str):
    """List tools available on a connected server."""
    tools = await mcp_manager.list_tools(server_id)
    return {
        "server": server_id,
        "tools": [
            {"name": t.name if hasattr(t, "name") else t.get("name", ""),
             "description": t.description if hasattr(t, "description") else t.get("description", "")}
            for t in tools
        ],
    }


# ── Chat history ─────────────────────────────────────────────────────────────
@app.get("/api/chats")
async def list_chats():
    return storage.get_all_chats()


@app.post("/api/chats/new")
async def create_chat(server: str = "", title: str = "New Chat"):
    return storage.create_chat(server, title)


@app.get("/api/chats/{chat_id}")
async def get_chat(chat_id: str):
    chat_data = storage.get_chat(chat_id)
    if not chat_data:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat_data


@app.delete("/api/chats/{chat_id}")
async def delete_chat(chat_id: str):
    storage.delete_chat(chat_id)
    return {"success": True}
