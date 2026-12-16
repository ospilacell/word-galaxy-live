import http from "node:http";
import { WebSocketServer, WebSocket } from "ws";
import { TikTokLiveConnection, WebcastEvent } from "tiktok-live-connector";

const PORT = Number(process.env.PORT || 3000);
const MAX_CLIENTS = Math.max(1, Number(process.env.MAX_BRIDGE_CLIENTS || 20));
const allowedOrigins = (process.env.ALLOWED_ORIGINS || "https://word-galaxy-live.enzonic.dev")
  .split(",").map((value) => value.trim()).filter(Boolean);
const server = http.createServer((req, res) => {
  if (req.url === "/health" || req.url === "/") {
    res.writeHead(200, { "content-type": "application/json; charset=utf-8" });
    res.end(JSON.stringify({ ok: true, service: "Word Galaxy LIVE bridge" }));
    return;
  }
  res.writeHead(404, { "content-type": "application/json; charset=utf-8" });
  res.end(JSON.stringify({ ok: false, error: "Not found" }));
});
const wss = new WebSocketServer({
  noServer: true,
  maxPayload: 2048,
  perMessageDeflate: false
});

server.on("upgrade", (req, socket, head) => {
  const origin = req.headers.origin;
  if (origin && allowedOrigins.length && !allowedOrigins.includes(origin)) {
    socket.write("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n");
    socket.destroy();
    return;
  }
  if (new URL(req.url, "http://localhost").pathname !== "/ws") {
    socket.write("HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n");
    socket.destroy();
    return;
  }
  if (wss.clients.size >= MAX_CLIENTS) {
    socket.write("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\n\r\n");
    socket.destroy();
    return;
  }
  wss.handleUpgrade(req, socket, head, (ws) => wss.emit("connection", ws, req));
});

function send(ws, payload) {
  if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(payload));
}
function safeText(value, max = 160) {
  return String(value ?? "").replace(/[\u0000-\u001f\u007f]/g, "").slice(0, max);
}

wss.on("connection", (ws) => {
  let connection = null;
  let closing = false;
  let heartbeat = true;

  ws.on("pong", () => { heartbeat = true; });
  const heartbeatTimer = setInterval(() => {
    if (!heartbeat) {
      ws.terminate();
      return;
    }
    heartbeat = false;
    if (ws.readyState === WebSocket.OPEN) ws.ping();
  }, 30000);

  const cleanup = async () => {
    if (closing) return;
    closing = true;
    clearInterval(heartbeatTimer);
    if (connection) {
      try { await connection.disconnect(); } catch { /* already disconnected */ }
      connection = null;
    }
  };

  ws.once("close", cleanup);
  ws.once("error", cleanup);

  const configTimer = setTimeout(() => {
    send(ws, { type: "status", state: "error", message: "Kirim konfigurasi connect dalam 30 detik." });
    ws.close(1008, "Configuration timeout");
  }, 30000);

  ws.once("message", async (raw) => {
    clearTimeout(configTimer);
    let config;
    try { config = JSON.parse(raw.toString()); } catch {
      send(ws, { type: "status", state: "error", message: "Format konfigurasi tidak valid." });
      ws.close(1008, "Invalid JSON");
      return;
    }
    const username = safeText(config?.username, 50).replace(/^@/, "").trim();
    if (config?.type !== "connect" || !username || /\s/.test(username)) {
      send(ws, { type: "status", state: "error", message: "Kirim type connect dan username TikTok yang valid." });
      ws.close(1008, "Invalid configuration");
      return;
    }

    send(ws, { type: "status", state: "connecting", message: "Menghubungkan ke LIVE @" + username });
    connection = new TikTokLiveConnection(username, { processInitialData: false });

    connection.on(WebcastEvent.CHAT, (event) => {
      send(ws, {
        type: "comment",
        username: safeText(event.user?.displayId || username, 50),
        nickname: safeText(event.user?.nickname || event.user?.displayId || username, 60),
        comment: safeText(event.content, 500)
      });
    });
    connection.on(WebcastEvent.LIKE, (event) => {
      send(ws, {
        type: "like",
        nickname: safeText(event.user?.nickname || event.user?.displayId || username, 60),
        count: Math.max(1, Number(event.count) || 1)
      });
    });
    connection.on(WebcastEvent.GIFT, (event) => {
      send(ws, {
        type: "gift",
        nickname: safeText(event.user?.nickname || event.user?.displayId || username, 60),
        gift: safeText(event.gift?.name || event.giftId || "Gift", 80),
        count: Math.max(1, Number(event.repeatCount) || 1),
        diamond_count: Math.max(0, Number(event.gift?.diamondCount) || 0)
      });
    });
    connection.on(WebcastEvent.FOLLOW, (event) => {
      send(ws, { type: "follow", nickname: safeText(event.user?.nickname || event.user?.displayId || username, 60) });
    });
    connection.on("error", (error) => {
      send(ws, { type: "status", state: "error", message: "TikTok LIVE: " + safeText(error?.message || "koneksi gagal", 120) });
    });
    connection.on("disconnected", () => {
      send(ws, { type: "status", state: "disconnected", message: "Koneksi TikTok LIVE terputus." });
      if (ws.readyState === WebSocket.OPEN) ws.close(1012, "TikTok LIVE disconnected");
    });
    connection.on(WebcastEvent.STREAM_END, () => {
      send(ws, { type: "status", state: "disconnected", message: "Siaran TikTok LIVE telah berakhir." });
      if (ws.readyState === WebSocket.OPEN) ws.close(1012, "TikTok LIVE ended");
    });

    try {
      const state = await connection.connect();
      send(ws, {
        type: "status",
        state: "connected",
        message: "Terhubung ke LIVE @" + username,
        room_id: safeText(state?.roomId || connection.roomId || "", 64)
      });
    } catch (error) {
      send(ws, {
        type: "status",
        state: "error",
        message: "Tidak dapat terhubung ke LIVE: " + safeText(error?.message || "periksa username atau status LIVE", 120)
      });
      if (ws.readyState === WebSocket.OPEN) ws.close(1012, "TikTok LIVE connection failed");
      await cleanup();
    }
  });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log("Word Galaxy LIVE bridge listening on port " + PORT);
});
