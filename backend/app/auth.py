"""OAuth flows for Figma and Box in the Unified MCP Platform."""

import uuid
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse

from app.config import settings
from app import storage, mcp_manager

router = APIRouter()


# ═════════════════════════════════════════════════════════════════════════════
#  Figma OAuth
# ═════════════════════════════════════════════════════════════════════════════

@router.get("/auth/figma/login")
async def figma_login():
    """Redirect user to Figma OAuth authorization page."""
    if not settings.FIGMA_CLIENT_ID:
        raise HTTPException(status_code=500, detail="FIGMA_CLIENT_ID is not configured.")

    redirect_uri = f"http://127.0.0.1:{settings.BACKEND_PORT}/auth/figma/callback"
    state = str(uuid.uuid4())
    return RedirectResponse(
        f"https://www.figma.com/oauth?"
        f"client_id={settings.FIGMA_CLIENT_ID}&"
        f"redirect_uri={redirect_uri}&"
        f"scope=current_user:read,file_content:read,file_metadata:read,file_comments:read,file_comments:write,file_versions:read&"
        f"state={state}&"
        f"response_type=code"
    )


@router.get("/auth/figma/callback")
async def figma_callback(code: str, state: str):
    """Handle Figma OAuth callback — exchange code for access token."""
    if not settings.FIGMA_CLIENT_ID or not settings.FIGMA_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Figma OAuth credentials not configured.")

    redirect_uri = f"http://127.0.0.1:{settings.BACKEND_PORT}/auth/figma/callback"

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.figma.com/v1/oauth/token",
            data={
                "client_id": settings.FIGMA_CLIENT_ID,
                "client_secret": settings.FIGMA_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "code": code,
                "grant_type": "authorization_code",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        data = resp.json()

        if "error" in data or resp.status_code != 200:
            raise HTTPException(status_code=400, detail=data.get("message", data.get("error", "Figma OAuth failed")))

        access_token = data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="No access token received from Figma")

        # Persist token and set it in MCP manager
        storage.save_token("figma", state, access_token)
        mcp_manager.set_token("figma", access_token)

        return RedirectResponse(f"{settings.FRONTEND_URL}?figma_connected=true")


@router.get("/auth/figma/status")
async def figma_status():
    """Check if Figma is connected (has OAuth token)."""
    token = mcp_manager.get_token("figma")
    return {"connected": token is not None}


# ═════════════════════════════════════════════════════════════════════════════
#  Box OAuth
# ═════════════════════════════════════════════════════════════════════════════

@router.get("/auth/box/login")
async def box_login():
    """Redirect user to Box OAuth authorization page."""
    if not settings.BOX_CLIENT_ID:
        raise HTTPException(status_code=500, detail="BOX_CLIENT_ID is not configured.")

    state = str(uuid.uuid4())
    query = urlencode({
        "response_type": "code",
        "client_id": settings.BOX_CLIENT_ID,
        "redirect_uri": settings.BOX_REDIRECT_URI,
        "state": state,
        "scope": settings.BOX_SCOPES,
    })
    return RedirectResponse(f"{settings.BOX_AUTH_URL}?{query}")


@router.get("/auth/box/callback")
async def box_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):
    """Handle Box OAuth callback and exchange code for access token."""
    if not settings.BOX_CLIENT_ID or not settings.BOX_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Box OAuth credentials not configured.")

    if error:
        detail = f"Box OAuth error: {error}"
        if error_description:
            detail = f"{detail} ({error_description})"
        raise HTTPException(status_code=400, detail=detail)

    if not code:
        raise HTTPException(status_code=400, detail="Missing Box OAuth code")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            settings.BOX_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": settings.BOX_CLIENT_ID,
                "client_secret": settings.BOX_CLIENT_SECRET,
                "redirect_uri": settings.BOX_REDIRECT_URI,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        data = resp.json()

        if "error" in data or resp.status_code != 200:
            raise HTTPException(status_code=400, detail=data.get("error_description", data.get("error", "Box OAuth failed")))

        access_token = data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="No access token received from Box")

        # Persist token and set it in MCP manager
        storage.save_token("box", state or str(uuid.uuid4()), access_token)
        mcp_manager.set_token("box", access_token)

        return RedirectResponse(f"{settings.FRONTEND_URL}?box_connected=true")


@router.get("/auth/box/status")
async def box_status():
    """Check if Box is connected (has OAuth token)."""
    token = mcp_manager.get_token("box")
    return {"connected": token is not None}


# ═════════════════════════════════════════════════════════════════════════════
#  Monday.com OAuth (token-based via Authorization header)
# ═════════════════════════════════════════════════════════════════════════════

@router.get("/auth/monday/login")
async def monday_login():
    """Redirect user to Monday.com OAuth authorization page."""
    if not settings.MONDAY_CLIENT_ID:
        raise HTTPException(status_code=500, detail="MONDAY_CLIENT_ID is not configured.")

    state = str(uuid.uuid4())
    # Monday OAuth endpoint (standard OAuth 2.0 parameters)
    query = urlencode({
        "response_type": "code",
        "client_id": settings.MONDAY_CLIENT_ID,
        "redirect_uri": settings.MONDAY_REDIRECT_URI,
        "state": state,
        "scope": settings.MONDAY_SCOPES,
    })
    return RedirectResponse(f"{settings.MONDAY_AUTH_URL}?{query}")


@router.get("/auth/monday/callback")
async def monday_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
):
    """Handle Monday.com OAuth callback and exchange code for access token."""
    if not settings.MONDAY_CLIENT_ID or not settings.MONDAY_CLIENT_SECRET:
        raise HTTPException(status_code=500, detail="Monday.com OAuth credentials not configured.")

    if error:
        detail = f"Monday.com OAuth error: {error}"
        if error_description:
            detail = f"{detail} ({error_description})"
        raise HTTPException(status_code=400, detail=detail)

    if not code:
        raise HTTPException(status_code=400, detail="Missing Monday.com OAuth code")

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            settings.MONDAY_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": settings.MONDAY_CLIENT_ID,
                "client_secret": settings.MONDAY_CLIENT_SECRET,
                "redirect_uri": settings.MONDAY_REDIRECT_URI,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        data = resp.json()

        if "error" in data or resp.status_code != 200:
            raise HTTPException(status_code=400, detail=data.get("error_description", data.get("error", "Monday.com OAuth failed")))

        access_token = data.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="No access token received from Monday.com")

        # Persist token and set it in MCP manager
        storage.save_token("monday", state or str(uuid.uuid4()), access_token)
        mcp_manager.set_token("monday", access_token)

        return RedirectResponse(f"{settings.FRONTEND_URL}?monday_connected=true")


@router.get("/auth/monday/status")
async def monday_status():
    """Check if Monday.com is connected (has OAuth token)."""
    token = mcp_manager.get_token("monday")
    return {"connected": token is not None}

