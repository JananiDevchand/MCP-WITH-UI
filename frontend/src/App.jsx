import React, { useState, useEffect, useRef, useCallback } from "react";
import { marked } from "marked";

/* ─── Icon SVGs ──────────────────────────────────────────────────────────── */
const Icons = {
  figma: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <path d="M5 5.5A3.5 3.5 0 018.5 2H12v7H8.5A3.5 3.5 0 015 5.5zM12 2h3.5a3.5 3.5 0 110 7H12V2zm0 12.5a3.5 3.5 0 117 0 3.5 3.5 0 01-7 0zm-7 0A3.5 3.5 0 018.5 11H12v3.5a3.5 3.5 0 01-7 0zM5 19a3.5 3.5 0 013.5-3.5H12V19a3.5 3.5 0 11-7 0z" />
    </svg>
  ),
  amplitude: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <path d="M12 2l8 20h-4.2l-1.7-4.6H9.9L8.2 22H4L12 2zm0 5.5L10.9 11h2.2L12 7.5z" />
    </svg>
  ),
  canva: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <rect x="3" y="3" width="8" height="8" rx="1" />
      <rect x="13" y="3" width="8" height="8" rx="1" />
      <rect x="3" y="13" width="8" height="8" rx="1" />
      <rect x="13" y="13" width="8" height="8" rx="1" />
    </svg>
  ),
  hex: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <path d="M4 3h6v6H4V3zm10 0h6v6h-6V3zM4 15h6v6H4v-6zm10 0h6v6h-6v-6z" />
    </svg>
  ),
  box: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <path d="M2 6.5A4.5 4.5 0 016.5 2H17.5A4.5 4.5 0 0122 6.5V17.5A4.5 4.5 0 0117.5 22H6.5A4.5 4.5 0 012 17.5V6.5zm5.2 2.8h9.6v1.9H7.2V9.3zm0 3.8h9.6V15H7.2v-1.9z" />
    </svg>
  ),
  asana: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <circle cx="6" cy="6" r="2" />
      <circle cx="18" cy="6" r="2" />
      <path d="M6 10v10M18 10v10M8 12h8" />
    </svg>
  ),
  monday: (
    <svg viewBox="0 0 24 24" fill="currentColor" width="20" height="20">
      <rect x="2" y="2" width="5" height="5" rx="0.5" />
      <rect x="8.5" y="2" width="5" height="5" rx="0.5" />
      <rect x="15" y="2" width="5" height="5" rx="0.5" />
      <rect x="2" y="8.5" width="5" height="5" rx="0.5" />
      <rect x="8.5" y="8.5" width="5" height="5" rx="0.5" />
      <rect x="15" y="8.5" width="5" height="5" rx="0.5" />
      <rect x="2" y="15" width="5" height="5" rx="0.5" />
      <rect x="8.5" y="15" width="5" height="5" rx="0.5" />
      <rect x="15" y="15" width="5" height="5" rx="0.5" />
    </svg>
  ),
  send: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="20" height="20">
      <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z" />
    </svg>
  ),
  plus: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="18" height="18">
      <path d="M12 5v14M5 12h14" />
    </svg>
  ),
  trash: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="16" height="16">
      <path d="M3 6h18M8 6V4h8v2M5 6l1 14h12l1-14M10 11v6M14 11v6" />
    </svg>
  ),
  check: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" width="14" height="14">
      <path d="M20 6L9 17l-5-5" />
    </svg>
  ),
  link: (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="14" height="14">
      <path d="M18 13v6a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2h6M15 3h6v6M10 14L21 3" />
    </svg>
  ),
};

const SERVER_COLORS = {
  figma: "#a259ff",
  amplitude: "#2f6df6",
  canva: "#0e9888",
  hex: "#f59e0b",
  box: "#2563eb",
  asana: "#635dff",
  monday: "#1f87e8",
};

const API_CANDIDATES = [
  import.meta.env.VITE_API_BASE_URL,
  "http://127.0.0.1:8000",
  "http://127.0.0.1:8001",
  "http://localhost:8000",
  "http://localhost:8001",
].filter(Boolean);

/* ─── Markdown renderer ──────────────────────────────────────────────────── */
marked.setOptions({ breaks: true, gfm: true });

function renderMarkdown(text) {
  if (!text) return "";
  return marked.parse(text);
}

/* ─── Main App ───────────────────────────────────────────────────────────── */
export default function App() {
  const [apiBase, setApiBase] = useState(API_CANDIDATES[0] || "http://127.0.0.1:8000");
  const [servers, setServers] = useState({});
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [showSlashMenu, setShowSlashMenu] = useState(false);
  const [slashFilter, setSlashFilter] = useState("");
  const [slashIndex, setSlashIndex] = useState(0);
  const [chats, setChats] = useState([]);
  const [activeChatId, setActiveChatId] = useState(null);
  const [connectingServer, setConnectingServer] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [toolsModal, setToolsModal] = useState({ open: false, serverId: null, serverName: "", tools: [], phase: "confirm" });

  const chatEndRef = useRef(null);
  const inputRef = useRef(null);

  const getApiOrder = useCallback(() => {
    const ordered = [apiBase, ...API_CANDIDATES];
    return [...new Set(ordered.filter(Boolean))];
  }, [apiBase]);

  const apiUrl = useCallback((path) => `${apiBase}${path}`, [apiBase]);

  /* ── Fetch servers ──────────────────────────────────────────────────────── */
  const fetchServers = useCallback(async () => {
    for (const base of getApiOrder()) {
      try {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 4000);
        console.log(`[DEBUG] Fetching servers from ${base}/api/servers`);
        const res = await fetch(`${base}/api/servers`, { signal: controller.signal });
        clearTimeout(timeout);
        if (!res.ok) continue;
        const data = await res.json();
        console.log("[DEBUG] Servers fetched:", data);
        setServers(data);
        if (base !== apiBase) {
          setApiBase(base);
          console.log(`[DEBUG] Switched API base to ${base}`);
        }
        return;
      } catch {
        // Try next candidate if the current backend port is unavailable.
      }
    }
    console.error("[ERROR] Failed to fetch servers from all API candidates");
    setServers({});
  }, [apiBase, getApiOrder]);

  const fetchChats = useCallback(async () => {
    try {
      console.log(`[DEBUG] Fetching chats from ${apiUrl("/api/chats")}`);
      const res = await fetch(apiUrl("/api/chats"));
      const data = await res.json();
      console.log("[DEBUG] Chats fetched:", data);
      setChats(data);
    } catch (e) {
      console.error("[ERROR] Failed to fetch chats:", e);
      setChats([]);
    }
  }, [apiUrl]);

  useEffect(() => {
    console.log("[STARTUP] Fetching initial data...");
    fetchServers();
    fetchChats();
    const interval = setInterval(fetchServers, 5000);
    return () => clearInterval(interval);
  }, [fetchServers, fetchChats]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  // Handle OAuth callback — user returned from provider auth page
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("figma_connected") === "true") {
      window.history.replaceState({}, "", "/");
      handleConnect("figma");
    }
    if (params.get("box_connected") === "true") {
      window.history.replaceState({}, "", "/");
      handleConnect("box");
    }
    if (params.get("monday_connected") === "true") {
      window.history.replaceState({}, "", "/");
      handleConnect("monday");
    }
  }, []);

  /* ── Server connection ──────────────────────────────────────────────────── */
  const handleConnect = async (serverId) => {
    setConnectingServer(serverId);
    try {
      let lastError = null;
      for (const base of getApiOrder()) {
        try {
          const controller = new AbortController();
          const timeout = setTimeout(() => controller.abort(), 8000);
          const res = await fetch(`${base}/api/servers/${serverId}/connect`, {
            method: "POST",
            signal: controller.signal,
          });
          clearTimeout(timeout);
          const data = await res.json();

          if (!res.ok) {
            throw new Error(data?.detail || data?.error || "Connect request failed");
          }

          if (base !== apiBase) {
            setApiBase(base);
            console.log(`[DEBUG] Switched API base to ${base} during connect`);
          }

          // Backend says we need OAuth — redirect to provider auth page.
          if (data.needs_auth && data.auth_url) {
            window.location.assign(`${base}${data.auth_url}`);
            return;
          }

          await fetchServers();
          return;
        } catch (err) {
          lastError = err;
        }
      }
      throw lastError || new Error("Connect failed across all API candidates");
    } catch (e) {
      console.error("Connect failed:", e);
    } finally {
      setConnectingServer(null);
    }
  };

  const handleDisconnect = async (serverId) => {
    try {
      await fetch(apiUrl(`/api/servers/${serverId}/disconnect`), { method: "POST" });
      await fetchServers();
    } catch (e) {
      console.error("Disconnect failed:", e);
    }
  };

  /* ── Chat management ────────────────────────────────────────────────────── */
  const handleNewChat = async () => {
    try {
      const res = await fetch(apiUrl("/api/chats/new"), { method: "POST" });
      const chat = await res.json();
      setActiveChatId(chat.id);
      setMessages([]);
      await fetchChats();
    } catch (e) {
      console.error("New chat failed:", e);
    }
  };

  const handleLoadChat = async (chatId) => {
    try {
      const res = await fetch(apiUrl(`/api/chats/${chatId}`));
      const data = await res.json();
      setActiveChatId(chatId);
      setMessages(
        (data.messages || []).map((m) => ({
          role: m.role,
          content: m.content,
          server: m.server,
          toolCalls: m.toolCalls,
        }))
      );
    } catch (e) {
      console.error("Load chat failed:", e);
    }
  };

  const handleDeleteChat = async (chatId, e) => {
    e.stopPropagation();
    await fetch(apiUrl(`/api/chats/${chatId}`), { method: "DELETE" });
    if (activeChatId === chatId) {
      setActiveChatId(null);
      setMessages([]);
    }
    await fetchChats();
  };

  /* ── Send message ───────────────────────────────────────────────────────── */
  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const messageText = input.trim();

    const userMsg = { role: "user", content: messageText };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setShowSlashMenu(false);
    setLoading(true);

    let chatId = activeChatId;
    if (!chatId) {
      try {
        const res = await fetch(apiUrl("/api/chats/new"), { method: "POST" });
        const chat = await res.json();
        chatId = chat.id;
        setActiveChatId(chatId);
      } catch (e) { /* continue */ }
    }

    try {
      console.log("[DEBUG] Sending message to /api/chat");
      const res = await fetch(apiUrl("/api/chat"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          message: messageText,
          chatId,
          history: messages.map((m) => ({ role: m.role, content: m.content })),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Chat request failed");

      console.log("[DEBUG] Response from /api/chat:", data);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.response,
          server: data.server,
          toolCalls: data.toolCalls,
        },
      ]);
    } catch (e) {
      console.error("[ERROR] Chat failed:", e);
      setMessages((prev) => [
        ...prev,
        { role: "system", content: `Error: ${e.message}` },
      ]);
    }

    setLoading(false);
    await fetchChats();
  };

  /* ── Input handling ─────────────────────────────────────────────────────── */
  const handleInputChange = (e) => {
    const val = e.target.value;
    setInput(val);

    if (val === "/") {
      setShowSlashMenu(true);
      setSlashFilter("");
      setSlashIndex(0);
    } else if (val.startsWith("/") && !val.includes(" ")) {
      setShowSlashMenu(true);
      setSlashFilter(val.slice(1).toLowerCase());
      setSlashIndex(0);
    } else {
      setShowSlashMenu(false);
    }
  };

  const filteredServers = Object.entries(servers).filter(([id]) =>
    id.toLowerCase().includes(slashFilter)
  );

  const handleKeyDown = (e) => {
    if (showSlashMenu && filteredServers.length > 0) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setSlashIndex((prev) => (prev + 1) % filteredServers.length);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        setSlashIndex((prev) => (prev - 1 + filteredServers.length) % filteredServers.length);
      } else if (e.key === "Enter" || e.key === "Tab") {
        e.preventDefault();
        const [selectedId] = filteredServers[slashIndex];
        selectSlashServer(selectedId);
      } else if (e.key === "Escape") {
        setShowSlashMenu(false);
      }
      return;
    }
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const selectSlashServer = (serverId) => {
    setInput(`/${serverId} `);
    setShowSlashMenu(false);
    inputRef.current?.focus();
  };

  /* ── Tools modal ─────────────────────────────────────────────────────── */
  const handleServerCardClick = (serverId) => {
    const srv = servers[serverId];
    if (!srv?.connected) return;
    setToolsModal({ open: true, serverId, serverName: srv.name, tools: [], phase: "confirm" });
  };

  const handleToolsConfirm = async () => {
    setToolsModal((prev) => ({ ...prev, phase: "loading" }));
    try {
      const res = await fetch(apiUrl(`/api/servers/${toolsModal.serverId}/tools`));
      const data = await res.json();
      setToolsModal((prev) => ({ ...prev, tools: data.tools || [], phase: "list" }));
    } catch {
      setToolsModal((prev) => ({ ...prev, tools: [], phase: "list" }));
    }
  };

  const closeToolsModal = () => setToolsModal({ open: false, serverId: null, serverName: "", tools: [], phase: "confirm" });

  /* ── Render ─────────────────────────────────────────────────────────────── */
  const connectedCount = Object.values(servers).filter((s) => s.connected).length;
  const serverList = Object.entries(servers);

  return (
    <div className="app">
      {/* ── Sidebar ─────────────────────────────────────────────────────── */}
      <aside className={`sidebar ${sidebarOpen ? "open" : "closed"}`}>
        <div className="sidebar-header">
          <div className="logo">
            <span className="logo-icon">⚡</span>
            <span className="logo-text">Unified MCP</span>
          </div>
          <span className="header-badge">{connectedCount}/{serverList.length}</span>
        </div>

        <div className="server-list">
          <div className="section-label">Services</div>
          {serverList.map(([id, srv]) => {
            const isConnecting = connectingServer === id || srv.connecting;
            const isConnected = srv.connected;

            return (
              <div
                key={id}
                className={`server-card ${isConnected ? "connected" : ""}`}
                onClick={() => isConnected && handleServerCardClick(id)}
              >
                <div className="server-card-left">
                  <div className="server-icon" style={{ color: SERVER_COLORS[id] || "#888" }}>
                    {Icons[id]}
                  </div>
                  <div className="server-info">
                    <span className="server-name">{srv.name}</span>
                    {isConnected ? (
                      <span className="server-status connected-status">{srv.toolCount} tools</span>
                    ) : isConnecting ? (
                      <span className="server-status connecting-status">Connecting…</span>
                    ) : (
                      <span className="server-status">Not connected</span>
                    )}
                  </div>
                </div>
                <div className="server-card-right">
                  {isConnected ? (
                    <>
                      <span className="status-indicator online">{Icons.check}</span>
                      <button
                        className="btn-sm btn-disconnect"
                        onClick={(e) => { e.stopPropagation(); handleDisconnect(id); }}
                      >✕</button>
                    </>
                  ) : (
                    <button
                      className="btn-sm btn-connect"
                      disabled={isConnecting}
                      onClick={(e) => { e.stopPropagation(); handleConnect(id); }}
                    >
                      {isConnecting ? (
                        <span className="btn-spinner" />
                      ) : (
                        <>
                          {Icons.link}
                          <span>{srv.connect_label || "Connect"}</span>
                        </>
                      )}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div className="chat-history">
          <div className="section-label">
            History
            <button className="btn-icon" onClick={handleNewChat} title="New Chat">{Icons.plus}</button>
          </div>
          <div className="chat-list">
            {chats.map((c) => (
              <div
                key={c.id}
                className={`chat-item ${activeChatId === c.id ? "active" : ""}`}
                onClick={() => handleLoadChat(c.id)}
              >
                <span className="chat-item-title">{c.title}</span>
                <button className="btn-icon btn-delete" onClick={(e) => handleDeleteChat(c.id, e)}>
                  {Icons.trash}
                </button>
              </div>
            ))}
            {chats.length === 0 && <div className="empty-chats">No conversations yet</div>}
          </div>
        </div>
      </aside>

      {/* ── Main ────────────────────────────────────────────────────────── */}
      <main className="main">
        <header className="topbar">
          <button className="btn-icon sidebar-toggle" onClick={() => setSidebarOpen((p) => !p)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="20" height="20">
              <path d="M3 12h18M3 6h18M3 18h18" />
            </svg>
          </button>
          <div className="topbar-title">
            <span>Figma + Amplitude + Canva + Hex + Box + Asana + Monday MCP</span>
            <span style={{ fontSize: "0.85em", color: "#888", marginLeft: "8px" }}>
              ({Object.values(servers).filter(s => s.connected).length} connected)
            </span>
          </div>
        </header>

        <div className="chat-viewport">
          {messages.length === 0 && (
            <div className="empty-state">
              <div className="empty-icon">⚡</div>
              <h2>Unified MCP Platform</h2>
              <p>Connect your services and start chatting.</p>
              <div className="suggestion-grid">
                {[
                  { server: "figma", text: "Get my Figma files" },
                  { server: "amplitude", text: "Show last 7 days event trends" },
                ].map((s, i) => (
                  <button
                    key={i}
                    className="suggestion-tile"
                    style={{ borderColor: SERVER_COLORS[s.server] + "33" }}
                    onClick={() => {
                      if (servers[s.server]?.connected) {
                        setInput(s.text);
                        inputRef.current?.focus();
                      } else {
                        handleConnect(s.server);
                      }
                    }}
                  >
                    <span className="suggestion-icon" style={{ color: SERVER_COLORS[s.server] }}>
                      {Icons[s.server]}
                    </span>
                    <span>{s.text}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} className={`message ${msg.role}`}>
              {msg.role === "assistant" && (
                <div
                  className="message-avatar"
                  style={{
                    background: "#a259ff",
                    color: "#fff",
                  }}
                >
                  🤖
                </div>
              )}
              <div className="message-body">
                {msg.role === "user" ? (
                  <div className="message-content user-content">{msg.content}</div>
                ) : (
                  <>
                    <div className="message-content" dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.content) }} />

                    {msg.toolCalls && msg.toolCalls.length > 0 && (
                      <details className="execution-results-details" style={{ marginTop: "8px" }}>
                        <summary style={{ cursor: "pointer", color: "#888", fontSize: "0.9em" }}>
                          ⚙️ Tools used ({msg.toolCalls.length})
                        </summary>
                        <div style={{ marginTop: "8px", paddingLeft: "12px", borderLeft: "2px solid #444" }}>
                          {msg.toolCalls.map((tc, i) => (
                            <div key={i} style={{ fontSize: "0.85em", marginBottom: "6px" }}>
                              <strong>{tc.server || "unknown"}</strong> → <code>{tc.tool}</code>
                            </div>
                          ))}
                        </div>
                      </details>
                    )}
                  </>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="message assistant">
              <div className="message-avatar thinking"><div className="dot-pulse" /></div>
              <div className="message-body"><div className="thinking-text">Thinking…</div></div>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        <div className="composer-container">
          {showSlashMenu && filteredServers.length > 0 && (
            <div className="slash-menu">
              <div className="slash-menu-header">Switch Service</div>
              {filteredServers.map(([id, srv], idx) => (
                <div
                  key={id}
                  className={`slash-item ${idx === slashIndex ? "selected" : ""}`}
                  onClick={() => selectSlashServer(id)}
                  onMouseEnter={() => setSlashIndex(idx)}
                >
                  <span className="slash-icon" style={{ color: SERVER_COLORS[id] || "#888" }}>
                    {Icons[id]}
                  </span>
                  <div className="slash-info">
                    <span className="slash-name">/{id}</span>
                    <span className="slash-desc">{srv.name}</span>
                  </div>
                  {srv.connected && <span className="slash-status connected">Connected</span>}
                </div>
              ))}
            </div>
          )}

          <div className="composer">
            <textarea
              ref={inputRef}
              className="composer-input"
              placeholder="Ask Figma, Amplitude, Canva, Hex, or Box (e.g., 'Search Hex projects' or 'List Box files')…"
              value={input}
              onChange={handleInputChange}
              onKeyDown={handleKeyDown}
              rows={1}
              onInput={(e) => {
                e.target.style.height = "auto";
                e.target.style.height = Math.min(e.target.scrollHeight, 120) + "px";
              }}
            />
            <button className="btn-send" onClick={sendMessage} disabled={loading || !input.trim()}>
              {Icons.send}
            </button>
          </div>
        </div>
      </main>
      {/* ── Tools Modal ────────────────────────────────────────────── */}
      {toolsModal.open && (
        <div className="modal-overlay" onClick={closeToolsModal}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <span className="modal-icon" style={{ color: SERVER_COLORS[toolsModal.serverId] || "#888" }}>
                {Icons[toolsModal.serverId]}
              </span>
              <h3>{toolsModal.serverName}</h3>
              <button className="btn-icon modal-close" onClick={closeToolsModal}>✕</button>
            </div>

            {toolsModal.phase === "confirm" && (
              <div className="modal-body">
                <p className="modal-question">View the list of available tools?</p>
                <div className="modal-actions">
                  <button className="modal-btn modal-btn-secondary" onClick={closeToolsModal}>No</button>
                  <button className="modal-btn modal-btn-primary" onClick={handleToolsConfirm}>Yes</button>
                </div>
              </div>
            )}

            {toolsModal.phase === "loading" && (
              <div className="modal-body">
                <div className="modal-loading"><span className="btn-spinner" /> Loading tools…</div>
              </div>
            )}

            {toolsModal.phase === "list" && (
              <div className="modal-body">
                <div className="modal-tool-count">{toolsModal.tools.length} tools available</div>
                <div className="modal-tool-list">
                  {toolsModal.tools.map((t, i) => (
                    <div key={i} className="modal-tool-item">
                      <span className="tool-name">⚙ {t.name}</span>
                      {t.description && <span className="tool-desc">{t.description}</span>}
                    </div>
                  ))}
                  {toolsModal.tools.length === 0 && <div className="empty-chats">No tools found</div>}
                </div>
                <div className="modal-actions">
                  <button className="modal-btn modal-btn-primary" onClick={closeToolsModal}>Close</button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
