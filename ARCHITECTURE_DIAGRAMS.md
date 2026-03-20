# Unified MCP Platform — Architecture Diagrams & Flows

## System Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                FRONTEND LAYER                                 │
│                     React (Vite) @ http://localhost:5173                      │
│                                                                               │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                          User Interface                                │  │
│  │                                                                        │  │
│  │  ┌─────────────────────┐  ┌──────────────────────────────────────┐   │  │
│  │  │  Chat Component     │  │  Server Status Panel                 │   │  │
│  │  │  - Input box        │  │  - Figma: Connected (42 tools)      │   │  │
│  │  │  - Message history  │  │  - Amplitude: Connecting...         │   │  │
│  │  │  - Markdown render  │  │  - Canva: Ready to connect          │   │  │
│  │  │                     │  │  - Box: Not connected               │   │  │
│  │  │  "Get my Figma"     │  │  - Hex: Connected (29 tools)        │   │  │
│  │  │  [Send]             │  │                                      │   │  │
│  │  └─────────────────────┘  │  [Sign in] [Disconnect]             │   │  │
│  │                           └──────────────────────────────────────┘   │  │
│  │                                                                        │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐ │  │
│  │  │ Tool Inspector Modal                                          │ │  │
│  │  │ - list-folder-items (Canva)                                   │ │  │
│  │  │ - search_projects (Hex)                                       │ │  │
│  │  │ - [View Details]                                              │ │  │
│  │  └─────────────────────────────────────────────────────────────────┘ │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                                                               │
└──────────────────────────────────────────────────────────────────────────────┘
                                    ↓↓ HTTP ↓↓
                    /api/servers  /api/chat  /auth/figma/...
                                    ↓↓
┌──────────────────────────────────────────────────────────────────────────────┐
│                            BACKEND LAYER                                      │
│              FastAPI @ http://127.0.0.1:8000 (Python 3.9+)                   │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                      API Router Layer (main.py)                      │   │
│  │                                                                      │   │
│  │  • GET /health                                                      │   │
│  │  • GET /api/servers         → MCP Manager → Server status dict     │   │
│  │  • POST /api/servers/X/connect   → Connect flow                    │   │
│  │  • POST /api/chat           → Chat Engine → OpenAI loop            │   │
│  │  • GET /auth/figma/login    → OAuth redirect                       │   │
│  │  • GET /auth/figma/callback → Token exchange & persist             │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                    ↓                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                       Chat Engine (chat.py)                         │   │
│  │                                                                      │   │
│  │  UNIFIED TOOL ROUTING LOOP:                                         │   │
│  │  ┌──────────────────────────────────────────────────────────────┐  │   │
│  │  │ 1. Build OpenAI tools from all connected servers            │  │   │
│  │  │    [figma_get_file, amplitude_get_users, hex_search_proj...]  │  │   │
│  │  │                                                              │  │   │
│  │  │ 2. System prompt: "You have access to X services..."       │  │   │
│  │  │                                                              │  │   │
│  │  │ 3. Append user message to conversation                      │  │   │
│  │  │                                                              │  │   │
│  │  │ 4. FOR loop (max 15 iterations):                            │  │   │
│  │  │    a. OpenAI chat.completions.create(tools=..., ...)       │  │   │
│  │  │    b. IF response.tool_calls is empty:                      │  │   │
│  │  │       - final_text = response.content; BREAK                │  │   │
│  │  │    c. IF response.tool_calls is not empty:                  │  │   │
│  │  │       - FOR each tool call:                                 │  │   │
│  │  │         i. Demux name: figma_get_file → (figma, get_file)  │  │   │
│  │  │         ii. Call MCP manager                                │  │   │
│  │  │         iii. Append result as {"role": "tool", content}    │  │   │
│  │  │         iv. Continue loop with tool result in context       │  │   │
│  │  │                                                              │  │   │
│  │  │ 5. Persist to storage.add_message(chat_id, ...)            │  │   │
│  │  │                                                              │  │   │
│  │  │ 6. Return {"response": final_text, "toolCalls": [...]}     │  │   │
│  │  └──────────────────────────────────────────────────────────────┘  │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                    ↓                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                    MCP Manager (mcp_manager.py)                      │   │
│  │                                                                      │   │
│  │  RUNTIME STATE:                                                      │   │
│  │  ├─ _figma_client: FigmaMCPClient | None                            │   │
│  │  ├─ _amplitude_client: AmplitudeMCPClient | None                    │   │
│  │  ├─ _canva_client: CanvaMCPClient | None                            │   │
│  │  ├─ _hex_client: HexMCPClient | None                                │   │
│  │  ├─ _box_client: BoxMCPClient | None                                │   │
│  │  ├─ _connected: {figma: True, amplitude: False, ...}               │   │
│  │  ├─ _tools_cache: {figma: [tool1, tool2, ...], ...}                │   │
│  │  └─ _tokens: {figma: "token...", box: "token...", ...}             │   │
│  │                                                                      │   │
│  │  PUBLIC API:                                                         │   │
│  │  • connect_server(server_id) → Spawn subprocess or HTTP client      │   │
│  │  • disconnect_server(server_id) → Clean up connection               │   │
│  │  • call_tool(server_id, name, args) → Route to correct client      │   │
│  │  • list_tools(server_id) → Return cached or fetch                   │   │
│  │  • set_token(provider, token) → Store OAuth token                   │   │
│  │  • get_all_server_status() → Return status dict                     │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                   ↓                  ↓                  ↓                     │
│            ┌──────────────────────────────────────────────┐                  │
│            │  MCP CLIENT IMPLEMENTATIONS                   │                  │
│            └──────────────────────────────────────────────┘                  │
│                                                                               │
│  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐    │
│  │  Figma Client      │  │ Amplitude Client   │  │  Canva Client      │    │
│  │  (stdio mode)      │  │ (stdio + mcp-rem)  │  │ (stdio + mcp-rem)  │    │
│  ├────────────────────┤  ├────────────────────┤  ├────────────────────┤    │
│  │ Transport: stdio   │  │ Transport: stdio   │  │ Transport: stdio   │    │
│  │ Command:           │  │ Command: npx       │  │ Command: npx       │    │
│  │   npx figma-..     │  │   mcp-remote       │  │   mcp-remote       │    │
│  │ Env: FIGMA_OAUTH   │  │ Args: <url> <port> │  │ Args: <url> <port> │    │
│  │ Port: None         │  │ Port: Dynamic (OS) │  │ Port: Dynamic (OS) │    │
│  │ Init: On call      │  │ Init: On call      │  │ Init: On call      │    │
│  │ Overhead: HIGH     │  │ Overhead: HIGH     │  │ Overhead: HIGH     │    │
│  └────────────────────┘  └────────────────────┘  └────────────────────┘    │
│                                                                               │
│  ┌────────────────────┐  ┌────────────────────────────────────────────┐    │
│  │  Hex Client        │  │  Box Client (JSON-RPC)                     │    │
│  │ (stdio + mcp-rem)  │  ├────────────────────────────────────────────┤    │
│  ├────────────────────┤  │ Transport: HTTP POST                        │    │
│  │ Transport: stdio   │  │ Auth: Bearer token  + Mcp-Session-Id       │    │
│  │ Command: npx       │  │ Endpoint: {BOX_MCP_URL}                    │    │
│  │   mcp-remote       │  │ Init: Once (persistent _session_id)        │    │
│  │ OAuth: In browser  │  │ Overhead: LOW                              │    │
│  │ Timeout: 180s      │  │ Thread safety: Single instance per service │    │
│  └────────────────────┘  └────────────────────────────────────────────┘    │
│                                                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                 OAuth & Token Management (auth.py)                   │   │
│  │                                                                      │   │
│  │  FIGMA OAUTH:                                                        │   │
│  │  1. GET /auth/figma/login                                           │   │
│  │     → RedirectResponse to figma.com/oauth?...                       │   │
│  │  2. User approves                                                    │   │
│  │     → Figma redirects to /auth/figma/callback?code=...              │   │
│  │  3. Backend POST to api.figma.com/v1/oauth/token                    │   │
│  │     ← Returns {access_token, ...}                                   │   │
│  │  4. storage.save_token("figma", session_id, token)                  │   │
│  │     mcp_manager.set_token("figma", token)                           │   │
│  │  5. Redirect to /?figma_connected=true                              │   │
│  │  6. Frontend auto-connects: POST /api/servers/figma/connect         │   │
│  │                                                                      │   │
│  │  BOX OAUTH: Same flow as Figma, different endpoints                 │   │
│  │                                                                      │   │
│  │  REMOTE MCP (Amplitude/Canva/Hex):                                  │   │
│  │  - OAuth handled by mcp-remote subprocess                           │   │
│  │  - User sees browser OAuth prompt during first list_tools()         │   │
│  │  - Auth timeout: 180 seconds                                        │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                    ↓                                          │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                 Persistent Storage (storage.py)                      │   │
│  │                                                                      │   │
│  │  FILE: backend/sessions.json                                        │   │
│  │  ┌────────────────────────────────────────────────────────────┐   │   │
│  │  │ {                                                          │   │   │
│  │  │   "sessions": {                                            │   │   │
│  │  │     "figma_uuid1": {                                       │   │   │
│  │  │       "provider": "figma",                                │   │   │
│  │  │       "token": "fkey_...",                                │   │   │
│  │  │       "created_at": "2026-03-20T15:40:13.334618"         │   │   │
│  │  │     },                                                    │   │   │
│  │  │     "box_uuid2": {...}                                   │   │   │
│  │  │   }                                                        │   │   │
│  │  │ }                                                          │   │   │
│  │  └────────────────────────────────────────────────────────────┘   │   │
│  │                                                                      │   │
│  │  FILE: backend/chats.json                                           │   │
│  │  ┌────────────────────────────────────────────────────────────┐   │   │
│  │  │ {                                                          │   │   │
│  │  │   "chats": {                                               │   │   │
│  │  │     "uuid1": {                                             │   │   │
│  │  │       "id": "uuid1",                                       │   │   │
│  │  │       "title": "get my figma files",                      │   │   │
│  │  │       "server": "figma",                                  │   │   │
│  │  │       "createdAt": "2026-03-20T15:40:13.334618",         │   │   │
│  │  │       "messages": [                                       │   │   │
│  │  │         {                                                 │   │   │
│  │  │           "role": "user",                                 │   │   │
│  │  │           "content": "get my figma files",               │   │   │
│  │  │           "server": "figma",                              │   │   │
│  │  │           "timestamp": "...",                             │   │   │
│  │  │           "toolCalls": [{...}]                            │   │   │
│  │  │         },                                                │   │   │
│  │  │         {                                                 │   │   │
│  │  │           "role": "assistant",                            │   │   │
│  │  │           "content": "Here are your Figma files: ...",   │   │   │
│  │  │           "server": "figma"                               │   │   │
│  │  │         }                                                 │   │   │
│  │  │       ]                                                   │   │   │
│  │  │     }                                                     │   │   │
│  │  │   }                                                        │   │   │
│  │  │ }                                                          │   │   │
│  │  └────────────────────────────────────────────────────────────┘   │   │
│  │                                                                      │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                                               │
└──────────────────────────────────────────────────────────────────────────────┘
                                    ↓↓
┌──────────────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL SERVICES (APIs)                              │
│                                                                               │
│  Figma API              Amplitude API           Canva API                    │
│  (Direct)               (via mcp-remote)        (via mcp-remote)             │
│  └─ OAuth redirects     └─ Browser auth         └─ Browser auth              │
│  └─ File access               └─ Events/users        └─ Designs/assets       │
│                         └─ Funnel queries       └─ Brand kits                │
│                                                                               │
│  Hex API                Box API                 OpenAI API                  │
│  (via mcp-remote)       (via JSON-RPC)          (Chat/Vision)               │
│  └─ Projects            └─ Folders/files        └─ Function calling         │
│  └─ Threads             └─ Content workflows    └─ Tool routing              │
│  └─ Analytics                                   └─ Intent understanding      │
│                                                                               │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## OAuth Flow Diagram

### Figma OAuth

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Browser                  Backend (8000)           Figma OAuth           │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  User clicks                                                            │
│  "Sign in"                                                              │
│       ↓                                                                 │
│  GET /auth/figma/login                                                 │
│       ───────────────────────────→  [Validate CLIENT_ID]              │
│                                      Generate STATE=uuid               │
│                                      BuildRedirect URL                │
│                                ────────→ https://www.figma.com/oauth?... │
│                                                        │                │
│                                   ←──────────────────  │                │
│                                   Redirect to browser   │                │
│  [Browser is redirected]←─────────────────────────────┘                │
│                                                                         │
│  User views                                                             │
│  Figma OAuth consent                                                    │
│  screen                                                                 │
│       ↓                                                                 │
│  [User clicks "Approve"]                                               │
│       ↓                                                                 │
│  Figma redirects to:                                                    │
│  /auth/figma/callback?code=<code>&state=<state>                       │
│       ↓                                                                 │
│  GET /auth/figma/callback?code=...&state=...                          │
│       ───────────────────────────→  [Validate state (SKIPPED ⚠️)]     │
│                                    Parse code                         │
│                                    POST to api.figma.com/v1/oauth/token:
│                                    {                                  │
│                                      client_id: CLIENT_ID             │
│                                      client_secret: CLIENT_SECRET      │
│                                      code: <code>                     │
│                                      redirect_uri: /auth/figma/callback
│                                    }                                  │
│                                    Figma responds: │
│                                    {access_token: "fkey_...", ...} ←───┤
│                                                                         │
│                                    Store in sessions.json              │
│                                    Set in mcp_manager._tokens          │
│                                    Build redirect URL:                 │
│                                    /?figma_connected=true              │
│  [Redirected]←─────────────────────────────────────────────────────┘  │
│  /?figma_connected=true                                                │
│       ↓                                                                 │
│  Frontend detects query param                                           │
│  Auto-calls: POST /api/servers/figma/connect                          │
│       ───────────────────────────→  Check token exists                 │
│                                    Spawn figma-developer-mcp           │
│                                    List tools                          │
│                                    Mark _connected["figma"] = True     │
│  [Returns 200]←───────────────────────────────────────────────────  │
│      {success: true, tools: 42}                                        │
│       ↓                                                                 │
│  [UI shows "Figma ✓ Connected"]                                        │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

### Remote MCP OAuth (Amplitude/Canva/Hex)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ Browser              Backend (8000)        mcp-remote        Provider   │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  Frontend: POST /api/servers/amplitude/connect                         │
│       ────────────────────────────→  Create AmplitudeMCPClient        │
│                                     Generate callback_port (OS chooses) │
│                                     Spawn subprocess:                  │
│                                     npx mcp-remote <url> <port> ... ↓│
│                                                                         │
│                              mcp-remote [subprocess]                  │
│                              Starts auth server on callback_port       │
│                              Registers OAuth callback handler          │
│                              Connects to Amplitude MCP endpoint        │
│                              Waits for user auth (180s timeout)        │
│                                                                         │
│                                    List tools → returns []  ↓          │
│                                    (No token yet, auth needed)         │
│                                                                         │
│                                    [Subprocess displays] ↓             │
│                                    "Auth needed. Open:"                │
│                                    http://127.0.0.1:<port>/auth       │
│                                                                         │
│  [Backend logs URI]                 ↓                                  │
│  [User must manually visit URL]     │                                  │
│  (Frontend could auto-open in dev)  │                                  │
│                                     │                                  │
│  Browser: http://127.0.0.1:<port>/auth                                │
│       ─────────────────────────────→ mcp-remote forwards to            │
│                                     Amplitude OAuth URL                │
│                                                    ↓                    │
│                                    Amplitude OAuth Dialog              │
│                                                    ↓                    │
│  [User clicks "Approve"]                          ↓                    │
│  Amplitude redirects:                ←─────────────┘                   │
│  /auth?code=<code>&state=<state>                                       │
│       ────────────────────────────→ mcp-remote receives               │
│                                    mcp-remote exchanges code for       │
│                                    access_token with Amplitude API     │
│                                    Stores token in subprocess memory   │
│                                    Returns success page                │
│  [Browser shows "Auth OK"]                                             │
│                                    ↓                                   │
│  Meanwhile, on backend:                                                │
│  List tools call completes:                                            │
│  list_tools_async() polls subprocess stdio for tools                   │
│  Subprocess now has token → returns tool list                         │
│                                    ↓                                   │
│  [Tool list cached in runner]                                          │
│  Return {success: true, tools: 29}                                     │
│       ←────────────────────────────────────────────────────────────   │
│  [Frontend shows "Amplitude ✓ Connected"]                              │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Tool Calling and Routing Flow

```
User: "Combine my Figma design with Amplitude user segment for personalization"

┌─────────────────────────────────────────────────────────────────────┐
│ 1. Frontend builds request:                                         │
│    POST /api/chat {                                                 │
│      message: "Combine my Figma design...",                        │
│      chatId: "uuid1",                                               │
│      history: [...]                                                │
│    }                                                                │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 2. Backend: Build Unified Tools                                     │
│    - Query all connected servers via mcp_manager                   │
│    - Figma tools: [get_file, list_files, get_image, ...]          │
│    - Amplitude tools: [get_users, get_events, create_cohort, ...]  │
│    - Namespace:                                                     │
│      figma_get_file, figma_list_files                              │
│      amplitude_get_users, amplitude_create_cohort                  │
│    - Build TOOL_NAME_MAP:                                          │
│      {                                                              │
│        "figma_get_file": {server: "figma", name: "get_file"},     │
│        "amplitude_get_users": {...}                                │
│      }                                                              │
│    - Clean JSON schemas for OpenAI                                 │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 3. Build messages list:                                             │
│    [                                                                │
│      {role: "system", content: "You are connected to Figma..."},   │
│      ... conversation history ...                                  │
│      {role: "user", content: "Combine my Figma design..."}         │
│    ]                                                                │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 4. ITERATION 1: OpenAI chat.completions.create()                   │
│                                                                     │
│    Request:                                                         │
│    {                                                                │
│      model: "gpt-4o-mini",                                          │
│      messages: [...],                                              │
│      tools: [                                                       │
│        {                                                            │
│          type: "function",                                          │
│          function: {                                                │
│            name: "figma_get_file",                                 │
│            description: "Get a Figma file...",                    │
│            parameters: {...}                                       │
│          }                                                          │
│        },                                                           │
│        {                                                            │
│          type: "function",                                          │
│          function: {                                                │
│            name: "amplitude_get_users",                            │
│            description: "Get users from Amplitude...",            │
│            parameters: {...}                                       │
│          }                                                          │
│        },                                                           │
│        ...                                                          │
│      ]                                                              │
│    }                                                                │
│                                                                     │
│    Response:                                                        │
│    {                                                                │
│      finish_reason: "tool_calls",                                  │
│      message: {                                                     │
│        content: null,                                              │
│        tool_calls: [                                               │
│          {                                                          │
│            id: "call_1",                                            │
│            function: {                                              │
│              name: "figma_get_file",                               │
│              arguments: "{\"file_id\": \"abc123\"}"                │
│            }                                                        │
│          },                                                         │
│          {                                                          │
│            id: "call_2",                                            │
│            function: {                                              │
│              name: "amplitude_get_users",                          │
│              arguments: "{\"limit\": 100, \"filter\": \"active\"}"│
│            }                                                        │
│          }                                                          │
│        ]                                                            │
│      }                                                              │
│    }                                                                │
│                                                                     │
│    Model decided to use: figma_get_file + amplitude_get_users      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 5. Execute Tool Calls:                                              │
│                                                                     │
│    FOR EACH tool_call in response.tool_calls:                      │
│                                                                     │
│      TOOL CALL 1: figma_get_file (call_id: "call_1")               │
│      ┌──────────────────────────────────────────────────────────┐  │
│      │ safe_name = "figma_get_file"                             │  │
│      │ mapping = TOOL_NAME_MAP["figma_get_file"]                │  │
│      │         = {server: "figma", name: "get_file"}            │  │
│      │ args = JSON.parse("{\"file_id\": \"abc123\"}")           │  │
│      │      = {file_id: "abc123"}                               │  │
│      │                                                          │  │
│      │ result = await mcp_manager.call_tool(                   │  │
│      │   "figma",                                              │  │
│      │   "get_file",                                           │  │
│      │   {file_id: "abc123"}                                   │  │
│      │ )                                                        │  │
│      │                                                          │  │
│      │ [mcp_manager routes to FigmaMCPClient]                  │  │
│      │ [FigmaMCPClient spawns: npx figma-developer-mcp]        │  │
│      │ [Subprocess receives: {tool: "get_file", args: ...}]    │  │
│      │ [Figma API call returns file data]                      │  │
│      │ [Result formatted as JSON string]                       │  │
│      │                                                          │  │
│      │ result_text = "{\n  \"id\": \"...\", \"name\": \"...\"..." │  │
│      │                                                          │  │
│      │ Append to messages:                                     │  │
│      │ {                                                        │  │
│      │   role: "tool",                                          │  │
│      │   tool_call_id: "call_1",                               │  │
│      │   name: "figma_get_file",                               │  │
│      │   content: result_text                                  │  │
│      │ }                                                        │  │
│      └──────────────────────────────────────────────────────────┘  │
│                                                                     │
│      TOOL CALL 2: amplitude_get_users (call_id: "call_2")          │
│      ┌──────────────────────────────────────────────────────────┐  │
│      │ safe_name = "amplitude_get_users"                        │  │
│      │ mapping = {server: "amplitude", name: "get_users"}       │  │
│      │ args = {limit: 100, filter: "active"}                   │  │
│      │                                                          │  │
│      │ result = await mcp_manager.call_tool(                   │  │
│      │   "amplitude", "get_users", {...}                       │  │
│      │ )                                                        │  │
│      │                                                          │  │
│      │ [mcp_manager routes to AmplitudeMCPClient]              │  │
│      │ [Spawns: npx mcp-remote <url> <port>]                  │  │
│      │ [Subprocess calls Amplitude API with stored token]      │  │
│      │ [Returns user list]                                     │  │
│      │                                                          │  │
│      │ result_text = "[{id: 1, user_id: 'u123'}, ...]"        │  │
│      │                                                          │  │
│      │ Append to messages with tool_call_id: "call_2"          │  │
│      └──────────────────────────────────────────────────────────┘  │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 6. ITERATION 2: OpenAI chat.completions.create()                   │
│                                                                     │
│    Request (now INCLUDING tool results in conversation):            │
│    {                                                                │
│      model: "gpt-4o-mini",                                          │
│      messages: [                                                    │
│        {role: "system", content: "..."},                           │
│        ... previous conversation ...                              │
│        {role: "user", content: "Combine my Figma design..."},      │
│        {role: "assistant", tool_calls: [call_1, call_2]},        │
│        {role: "tool", tool_call_id: "call_1", content: "<file>..."}, │
│        {role: "tool", tool_call_id: "call_2", content: "[users]..."}, │
│      ],                                                             │
│      tools: [...all tools again...]                               │
│    }                                                                │
│                                                                     │
│    Response:                                                        │
│    {                                                                │
│      finish_reason: "stop",        ← No more tool calls!           │
│      message: {                                                     │
│        content: "Based on your Figma design with...",             │
│        tool_calls: None                                            │
│      }                                                              │
│    }                                                                │
│                                                                     │
│    final_text = "Based on your Figma design..."                   │
│    BREAK from loop                                                 │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 7. Persist to chat history:                                         │
│                                                                     │
│    storage.add_message(                                            │
│      "uuid1",                                                       │
│      "user",                                                        │
│      "Combine my Figma design...",                                │
│      "multi",                                                       │
│      [{                                                             │
│        tool: "get_file",                                           │
│        server: "figma",                                            │
│        args: {file_id: "abc123"}                                  │
│      }, {                                                           │
│        tool: "get_users",                                          │
│        server: "amplitude",                                        │
│        args: {limit: 100, filter: "active"}                      │
│      }]                                                             │
│    )                                                                │
│                                                                     │
│    storage.add_message(                                            │
│      "uuid1",                                                       │
│      "assistant",                                                  │
│      "Based on your Figma design with...",                        │
│      "multi",                                                       │
│      None  ← No tool calls in final response                      │
│    )                                                                │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 8. Return response:                                                 │
│    {                                                                │
│      response: "Based on your Figma design with...",              │
│      server: "multi",                                              │
│      toolCalls: [                                                  │
│        {tool: "get_file", server: "figma", args: {...}},         │
│        {tool: "get_users", server: "amplitude", args: {...}}     │
│      ]                                                              │
│    }                                                                │
└─────────────────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────────────────┐
│ 9. Frontend receives response and displays:                         │
│    - Message text (parsed as Markdown)                             │
│    - Tool calls executed (in collapsible section)                  │
│    - Chat added to history                                         │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Component Interaction Diagram

```
┌────────────────────────────────────────────────────────────────────────┐
│                          React Components                              │
│                                                                        │
│  ┌──────────────┐            ┌────────────────────────────────────┐  │
│  │  App.jsx     │            │  Server Status Panel              │  │
│  │  (Manager)   │────────────│  - figma: ○● (Connected)         │  │
│  │              │  setState  │  - amplitude: ○ (Not connected)   │  │
│  │  State:      │            │  - canva: ○ (Connecting...)      │  │
│  │  - servers   │            │                                    │  │
│  │  - messages  │    ↓       │  Buttons:                         │  │
│  │  - loading   │    ↓       │  - [Sign in] [Disconnect]        │  │
│  │  - chats     │    ↓       │  - [Tools Modal]                 │  │
│  │  - activeChatId  ↓       │                                    │  │
│  │              │    ↓       └────────────────────────────────────┘  │
│  └──────────────┘    ↓                                                │
│         │            ↓       ┌────────────────────────────────────┐  │
│         │            ↓       │  Chat Area                         │  │
│         │            ↓       │  - Message List (scroll)           │  │
│         │            ↓       │    - User: "Get my Figma files"   │  │
│         │            ↓       │    - Assistant: "Here are..."     │  │
│         │            ↓       │    - [Tool Calls Exec: get_file]  │  │
│         │            ↓       │  - Input Box                      │  │
│         │            ↓       │    [Get my designs] [Send]        │  │
│         │            ↓       │                                    │  │
│         │            ↓       └────────────────────────────────────┘  │
│         │            ↓                                                │
│         └────────────→ Triggers:                                      │
│                       - GET /api/servers               (on mount)    │
│                       - Poll /api/servers (while connecting)         │
│                       - POST /api/servers/{id}/connect               │
│                       - GET /api/chats                               │
│                       - POST /api/chat (user input)                  │
│                       - POST /api/chats/new                          │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
                            ↓↓ HTTP ↓↓
┌────────────────────────────────────────────────────────────────────────┐
│                      FastAPI Route Handlers                            │
│                                                                        │
│  @app.get("/api/servers")                                              │
│  ├─→ mcp_manager.get_all_server_status()                              │
│  └─→ [{id, name, connected, connecting, toolCount}, ...]             │
│                                                                        │
│  @app.post("/api/servers/{id}/connect")                               │
│  ├─→ mcp_manager.connect_server(id)                                   │
│  ├─→ Spawns client subprocess or HTTP connection                     │
│  ├─→ Caches tools                                                    │
│  └─→ {success, tools, message} or {needs_auth, auth_url}            │
│                                                                        │
│  @app.get("/api/servers/{id}/tools")                                  │
│  ├─→ mcp_manager.list_tools(id)                                      │
│  └─→ {server, tools: [{name, description}, ...]}                     │
│                                                                        │
│  @app.post("/api/chat")                                               │
│  ├─→ chat.chat_endpoint(ChatRequest)                                 │
│  ├─→ Builds unified tools from all connected servers                 │
│  ├─→ Runs OpenAI loop (max 15 iterations)                            │
│  └─→ {response, server, toolCalls}                                   │
│                                                                        │
│  @app.get("/auth/figma/login")                                        │
│  ├─→ RedirectResponse to Figma OAuth endpoint                         │
│                                                                        │
│  @app.get("/auth/figma/callback")                                     │
│  ├─→ Exchange code for token                                         │
│  ├─→ storage.save_token()                                            │
│  ├─→ mcp_manager.set_token()                                         │
│  └─→ RedirectResponse to /?figma_connected=true                      │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
                            ↓↓
┌────────────────────────────────────────────────────────────────────────┐
│                         MCP Clients & Storage                          │
│                                                                        │
│  FigmaMCPClient / AmplitudeMCPClient / CanvaMCPClient / ...          │
│  ├─→ Spawn subprocess (stdio) or HTTP client                          │
│  ├─→ list_tools_async() → [Tool objects]                             │
│  └─→ call_tool_async(name, args) → Result                            │
│                                                                        │
│  Storage (JSON files)                                                  │
│  ├─→ sessions.json: {provider: token, created_at}                    │
│  └─→ chats.json: {id, title, messages: [{role, content, toolCalls}]} │
│                                                                        │
└────────────────────────────────────────────────────────────────────────┘
```

---

## Configuration & Environment Dependencies

```
Environment Config (.env)
├─ OPENAI_API_KEY=sk-...  [REQUIRED]
├─ OPENAI_MODEL=gpt-4o-mini
│
├─ Figma OAuth
│  ├─ FIGMA_CLIENT_ID=xxxxx  [REQUIRED]
│  ├─ FIGMA_CLIENT_SECRET=xxxxx  [REQUIRED]
│  └─ (Redirect URI: http://127.0.0.1:8000/auth/figma/callback)
│
├─ Box OAuth
│  ├─ BOX_CLIENT_ID=xxxxx  [REQUIRED]
│  ├─ BOX_CLIENT_SECRET=xxxxx  [REQUIRED]
│  ├─ BOX_AUTH_URL=https://account.box.com/api/oauth2/authorize
│  ├─ BOX_TOKEN_URL=https://api.box.com/oauth2/token
│  ├─ BOX_MCP_URL=https://mcp.box.com  [or local proxy]
│  ├─ BOX_REDIRECT_URI=http://127.0.0.1:8000/auth/box/callback
│  └─ BOX_SCOPES=root_readwrite
│
├─ Remote MCP URLs
│  ├─ AMPLITUDE_MCP_URL=https://mcp.amplitude.com/mcp
│  ├─ CANVA_MCP_URL=https://mcp.canva.com/mcp
│  └─ HEX_MCP_URL=https://app.hex.tech/mcp
│
├─ Remote MCP Commands [defaults: npx mcp-remote]
│  ├─ AMPLITUDE_MCP_COMMAND=npx
│  ├─ AMPLITUDE_MCP_PACKAGE=mcp-remote
│  ├─ CANVA_MCP_COMMAND=npx
│  ├─ CANVA_MCP_PACKAGE=mcp-remote
│  ├─ HEX_MCP_COMMAND=npx
│  └─ HEX_MCP_PACKAGE=mcp-remote
│
├─ App Config
│  ├─ FRONTEND_URL=http://localhost:5173
│  └─ PORT=8000
└─ Stored in .env file in backend/ directory
```

---

## Error Handling Flow

```
User Input → API Request
     ↓
Try:
  - Validate ChatRequest
  - Build unified tools from connected servers
  - Call OpenAI API
  - Execute tool calls
  - Persist to storage
     ↓
Except HTTPException:
  - Re-raise with status code + detail
  - Frontend receives error response
     ↓
Except Generic Exception:
  - Log error
  - Return HTTPException(500, detail=str(e))
  - Frontend displays "Chat error: ..."

Tool Execution Errors:
  - If mcp_manager.call_tool raises:
    - result_text = "Error executing tool: {error}"
    - Append to messages as tool result
    - Model contextually handles error
    - User sees result with diagnostic info

OAuth Errors:
  - Figma token missing → needs_auth: true, auth_url: "/auth/figma/login"
  - Box token expired → Clear token, force re-auth
  - Remote MCP auth timeout → Timeout error after 180s

Connection Errors:
  - Server subprocess fails to start:
    - Mark _connected[server] = False
    - Return {success: false, error: "..."}
  - Server disconnects mid-call:
    - Tool call fails with RuntimeError
    - User sees error in chat
    - Manual disconnect recommended
```

---

This comprehensive architecture provides:

- ✅ Multi-service aggregation
- ✅ Unified chat interface
- ✅ OAuth-backed authentication
- ✅ OpenAI function routing
- ✅ Persistent state
- ⚠️ Needs production hardening
