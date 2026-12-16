import test, { before, after } from "node:test";
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { WebSocket } from "ws";

const port = Number(process.env.TEST_PORT || 18765);
const base = `http://127.0.0.1:${port}`;
const player = `CI Player ${process.pid} ${Date.now()}`;
let server;

async function waitForReady() {
  const deadline = Date.now() + 20000;
  while (Date.now() < deadline) {
    try {
      const response = await fetch(`${base}/health/ready`);
      if (response.ok) return;
    } catch {}
    await new Promise((resolve) => setTimeout(resolve, 250));
  }
  throw new Error("Node production server did not become ready within 20 seconds");
}

before(async () => {
  if (!process.env.DATABASE_URL) throw new Error("DATABASE_URL is required for production server integration tests");
  server = spawn(process.execPath, ["server.mjs"], {
    cwd: process.cwd(),
    env: { ...process.env, PORT: String(port), ALLOWED_ORIGINS: "" },
    stdio: "ignore"
  });
  server.once("exit", (code) => {
    if (code !== null && code !== 0) process.stderr.write(`server.mjs exited with code ${code}\\n`);
  });
  await waitForReady();
});

after(async () => {
  if (server && server.exitCode === null) {
    server.kill("SIGTERM");
    await Promise.race([once(server, "exit"), new Promise((resolve) => setTimeout(resolve, 5000))]);
    if (server.exitCode === null) server.kill("SIGKILL");
  }
});

test("Node production server serves the game and readiness endpoint", async () => {
  const home = await fetch(base);
  assert.equal(home.status, 200);
  assert.match(home.headers.get("content-type") || "", /text\/html/);
  assert.match(await home.text(), /WORD GALAXY/);
  const ready = await fetch(`${base}/health/ready`);
  assert.equal(ready.status, 200);
  assert.deepEqual(await ready.json(), { ok: true, database: "postgresql" });
});

test("PostgreSQL score writes persist into leaderboard and Global MVP", async () => {
  const write = await fetch(`${base}/api/scores`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ player, points: 17, category: "CI TEST", answer: "GALAXY" })
  });
  assert.equal(write.status, 201);
  assert.deepEqual(await write.json(), { ok: true, player, points_added: 17 });

  const board = await fetch(`${base}/api/leaderboard?limit=100`);
  assert.equal(board.status, 200);
  const entries = (await board.json()).entries;
  assert.ok(entries.some((entry) => entry.player === player && entry.points === 17));

  const mvp = await fetch(`${base}/api/mvp`);
  assert.equal(mvp.status, 200);
  const currentMvp = (await mvp.json()).mvp;
  assert.ok(currentMvp);
  assert.equal(typeof currentMvp.player, "string");
  assert.equal(typeof currentMvp.points, "number");
});

test("repeated rounds accumulate score for the same player", async () => {
  const secondRound = await fetch(base + "/api/scores", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ player, points: 7, category: "ROUND 2", answer: "PLANET" })
  });
  assert.equal(secondRound.status, 201);
  const board = await fetch(base + "/api/leaderboard?limit=100");
  const entries = (await board.json()).entries;
  const playerRow = entries.find((entry) => entry.player === player);
  assert.ok(playerRow);
  assert.equal(playerRow.points, 24);
});

test("score API rejects invalid points and leaderboard bounds", async () => {
  const invalid = await fetch(`${base}/api/scores`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ player, points: 45 })
  });
  assert.equal(invalid.status, 422);
  assert.equal((await fetch(`${base}/api/leaderboard?limit=101`)).status, 422);
});

test("WebSocket bridge validates the initial TikTok connection message", async () => {
  const socket = new WebSocket(`ws://127.0.0.1:${port}/bridge/ws`);
  await once(socket, "open");
  const messagePromise = once(socket, "message");
  const closePromise = once(socket, "close");
  socket.send(JSON.stringify({ type: "connect", username: "invalid user" }));
  const [raw] = await messagePromise;
  const message = JSON.parse(raw.toString());
  assert.equal(message.type, "status");
  assert.equal(message.state, "error");
  const [code] = await closePromise;
  assert.equal(code, 1008);
});



test("score API returns client errors for malformed and oversized JSON bodies", async () => {
  const malformed = await fetch(`${base}/api/scores`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: "{not-json"
  });
  assert.equal(malformed.status, 400);
  assert.deepEqual(await malformed.json(), { detail: "Invalid JSON body" });

  const oversized = await fetch(`${base}/api/scores`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ player: "x".repeat(17000), points: 1 })
  });
  assert.equal(oversized.status, 413);
  assert.deepEqual(await oversized.json(), { detail: "Request body too large" });
});

test("health endpoint stays available without exposing database details", async () => {
  const response = await fetch(`${base}/health`);
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { ok: true, service: "Word Galaxy LIVE" });
});

test("WebSocket bridge rejects requests outside its dedicated path", async () => {
  const socket = new WebSocket(`ws://127.0.0.1:${port}/not-the-bridge`);
  const [error] = await once(socket, "error");
  assert.match(error.message, /Unexpected server response: 404/);
});

test("WebSocket bridge rejects untrusted browser origins", async () => {
  const socket = new WebSocket(`ws://127.0.0.1:${port}/bridge/ws`, {
    headers: { Origin: "https://untrusted.example" }
  });
  const [error] = await once(socket, "error");
  assert.match(error.message, /Unexpected server response: 403/);
});

test("WebSocket bridge reports malformed configuration and closes cleanly", async () => {
  const socket = new WebSocket(`ws://127.0.0.1:${port}/bridge/ws`);
  await once(socket, "open");
  const messagePromise = once(socket, "message");
  const closePromise = once(socket, "close");
  socket.send("{not-json");
  const [raw] = await messagePromise;
  const message = JSON.parse(raw.toString());
  assert.equal(message.type, "status");
  assert.equal(message.state, "error");
  assert.match(message.message, /Format konfigurasi tidak valid/);
  const [code] = await closePromise;
  assert.equal(code, 1008);
});
