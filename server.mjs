import http from "node:http";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import pg from "pg";
import { WebSocketServer, WebSocket } from "ws";
import { TikTokLiveConnection, WebcastEvent } from "tiktok-live-connector";

const { Pool } = pg;
const PORT = Number(process.env.PORT || 8000);
const DATABASE_URL = process.env.DATABASE_URL;
const MAX_BRIDGE_CLIENTS = Math.max(1, Number(process.env.MAX_BRIDGE_CLIENTS || 20));
const allowedOrigins = (process.env.ALLOWED_ORIGINS || "https://word-galaxy-live.enzonic.dev")
  .split(",").map((value) => value.trim()).filter(Boolean);
const pool = DATABASE_URL ? new Pool({
  connectionString: DATABASE_URL,
  connectionTimeoutMillis: 5000,
  max: 10,
  idleTimeoutMillis: 30000
}) : null;
let schemaReady;

async function ensureSchema() {
  if (!pool) throw new Error("DATABASE_URL is not configured");
  if (!schemaReady) {
    schemaReady = pool.query(`CREATE TABLE IF NOT EXISTS player_scores (
      player TEXT PRIMARY KEY,
      points BIGINT NOT NULL DEFAULT 0,
      last_category TEXT NOT NULL DEFAULT '',
      last_answer TEXT NOT NULL DEFAULT '',
      updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) `).catch((error) => {
      schemaReady = null;
      throw error;
    });
  }
  await schemaReady;
}
function sendJson(res, status, payload) {
  res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
  res.end(JSON.stringify(payload));
}
async function readJson(req, maxBytes = 16384) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > maxBytes) throw new Error("Request body too large");
    chunks.push(chunk);
  }
  return JSON.parse(Buffer.concat(chunks).toString("utf8"));
}
function cleanText(value, max) {
  return String(value ?? "").replace(/[\u0000-\u001f\u007f]/g, "").slice(0, max);
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url || "/", "http://localhost");
  try {
    if (req.method === "GET" && url.pathname === "/") {
      const html = await readFile(resolve("index.html"));
      res.writeHead(200, { "content-type": "text/html; charset=utf-8", "cache-control": "no-cache" });
      res.end(html);
      return;
    }
    if (req.method === "GET" && url.pathname === "/health") {
      sendJson(res, 200, { ok: true, service: "Word Galaxy LIVE" });
      return;
    }
    if (req.method === "GET" && url.pathname === "/health/ready") {
      await ensureSchema();
      await pool.query("SELECT COUNT(*) FROM player_scores");
      sendJson(res, 200, { ok: true, database: "postgresql" });
      return;
    }
    if (req.method === "POST" && url.pathname === "/api/scores") {
      const body = await readJson(req);
      const player = cleanText(body.player, 40).trim().replace(/\s+/g, " ");
      const points = Number(body.points);
      const category = cleanText(body.category, 80);
      const answer = cleanText(body.answer, 80);
      if (!player || !Number.isInteger(points) || points < 1 || points > 44) {
        sendJson(res, 422, { detail: "Invalid player or points" });
        return;
      }
      await ensureSchema();
      await pool.query(`INSERT INTO player_scores
        (player, points, last_category, last_answer, updated_at)
        VALUES ($1, $2, $3, $4, CURRENT_TIMESTAMP)
        ON CONFLICT (player) DO UPDATE SET
          points = player_scores.points + EXCLUDED.points,
          last_category = EXCLUDED.last_category,
          last_answer = EXCLUDED.last_answer,
          updated_at = CURRENT_TIMESTAMP`,
      [player, points, category, answer]);
      sendJson(res, 201, { ok: true, player, points_added: points });
      return;
    }
    if (req.method === "GET" && url.pathname === "/api/leaderboard") {
      const limit = Number(url.searchParams.get("limit") || 20);
      if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
        sendJson(res, 422, { detail: "Limit must be between 1 and 100" });
        return;
      }
      await ensureSchema();
      const result = await pool.query(
        "SELECT player, points FROM player_scores ORDER BY points DESC, player ASC LIMIT $1",
        [limit]
      );
      sendJson(res, 200, { ok: true, entries: result.rows.map((row) => ({ player: row.player, points: Number(row.points) })) });
      return;
    }
    if (req.method === "GET" && url.pathname === "/api/mvp") {
      await ensureSchema();
      const result = await pool.query(
        "SELECT player, points FROM player_scores ORDER BY points DESC, player ASC LIMIT 1"
      );
      const row = result.rows[0];
      sendJson(res, 200, { ok: true, mvp: row ? { player: row.player, points: Number(row.points) } : null });
      return;
    }
    sendJson(res, 404, { detail: "Not found" });
  } catch (error) {
    console.error("Request failed:", error?.message || error);
    const status = error?.message === "Request body too large" ? 413 : 503;
    sendJson(res, status, { detail: status === 413 ? "Request body too large" : "Service temporarily unavailable" });
  }
});

const wss = new WebSocketServer({ noServer: true, maxPayload: 2048, perMessageDeflate: false });
server.on("upgrade", (req, socket, head) => {
  const origin = req.headers.origin;
  const pathname = new URL(req.url || "/", "http://localhost").pathname;
  if (origin && allowedOrigins.length && !allowedOrigins.includes(origin)) {
    socket.write("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n");
    socket.destroy();
    return;
  }
  if (pathname !== "/bridge/ws") {
    socket.write("HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n");
    socket.destroy();
    return;
  }
  if (wss.clients.size >= MAX_BRIDGE_CLIENTS) {
    socket.write("HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\n\r\n");
    socket.destroy();
    return;
  }
  wss.handleUpgrade(req, socket, head, (ws) => wss.emit("connection", ws, req));
});

function wsSend(ws, payload) {
  if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(payload));
}
wss.on("connection", (ws) => {
  let connection = null;
  let closing = false;
  let heartbeat = true;
  ws.on("pong", () => { heartbeat = true; });
  const heartbeatTimer = setInterval(() => {
    if (!heartbeat) { ws.terminate(); return; }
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
    wsSend(ws, { type: "status", state: "error", message: "Kirim konfigurasi connect dalam 30 detik." });
    ws.close(1008, "Configuration timeout");
  }, 30000);

  ws.once("message", async (raw) => {
    clearTimeout(configTimer);
    let config;
    try { config = JSON.parse(raw.toString()); } catch {
      wsSend(ws, { type: "status", state: "error", message: "Format konfigurasi tidak valid." });
      ws.close(1008, "Invalid JSON");
      return;
    }
    const username = cleanText(config?.username, 50).replace(/^@/, "").trim();
    if (config?.type !== "connect" || !username || /\s/.test(username)) {
      wsSend(ws, { type: "status", state: "error", message: "Kirim type connect dan username TikTok yang valid." });
      ws.close(1008, "Invalid configuration");
      return;
    }
    wsSend(ws, { type: "status", state: "connecting", message: "Menghubungkan ke LIVE @" + username });
    connection = new TikTokLiveConnection(username, { processInitialData: false });

    connection.on(WebcastEvent.CHAT, (event) => wsSend(ws, {
      type: "comment",
      username: cleanText(event.user?.displayId || username, 50),
      nickname: cleanText(event.user?.nickname || event.user?.displayId || username, 60),
      comment: cleanText(event.content, 500)
    }));
    connection.on(WebcastEvent.LIKE, (event) => wsSend(ws, {
      type: "like",
      nickname: cleanText(event.user?.nickname || event.user?.displayId || username, 60),
      count: Math.max(1, Number(event.count) || 1)
    }));
    connection.on(WebcastEvent.GIFT, (event) => wsSend(ws, {
      type: "gift",
      nickname: cleanText(event.user?.nickname || event.user?.displayId || username, 60),
      gift: cleanText(event.gift?.name || event.giftId || "Gift", 80),
      count: Math.max(1, Number(event.repeatCount) || 1),
      diamond_count: Math.max(0, Number(event.gift?.diamondCount) || 0)
    }));
    connection.on(WebcastEvent.FOLLOW, (event) => wsSend(ws, {
      type: "follow",
      nickname: cleanText(event.user?.nickname || event.user?.displayId || username, 60)
    }));
    connection.on("error", (error) => wsSend(ws, {
      type: "status", state: "error", message: "TikTok LIVE: " + cleanText(error?.message || "koneksi gagal", 120)
    }));
    connection.on("disconnected", () => {
      wsSend(ws, { type: "status", state: "disconnected", message: "Koneksi TikTok LIVE terputus." });
      if (ws.readyState === WebSocket.OPEN) ws.close(1012, "TikTok LIVE disconnected");
    });
    connection.on(WebcastEvent.STREAM_END, () => {
      wsSend(ws, { type: "status", state: "disconnected", message: "Siaran TikTok LIVE telah berakhir." });
      if (ws.readyState === WebSocket.OPEN) ws.close(1012, "TikTok LIVE ended");
    });

    try {
      const state = await connection.connect();
      wsSend(ws, {
        type: "status", state: "connected",
        message: "Terhubung ke LIVE @" + username,
        room_id: cleanText(state?.roomId || connection.roomId || "", 64)
      });
    } catch (error) {
      wsSend(ws, {
        type: "status", state: "error",
        message: "Tidak dapat terhubung ke LIVE: " + cleanText(error?.message || "periksa username atau status LIVE", 120)
      });
      if (ws.readyState === WebSocket.OPEN) ws.close(1012, "TikTok LIVE connection failed");
      await cleanup();
    }
  });
});

server.listen(PORT, "0.0.0.0", () => {
  console.log("Word Galaxy LIVE listening on port " + PORT);
});
process.once("SIGTERM", async () => {
  for (const ws of wss.clients) ws.close(1001, "Server shutting down");
  await pool?.end();
  server.close(() => process.exit(0));
});
