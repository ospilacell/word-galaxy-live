import test from "node:test";
import assert from "node:assert/strict";
import { normalizeTikTokEvent } from "../lib/live-events.mjs";

test("comment events preserve viewer identity and sanitize message text", () => {
  assert.deepEqual(normalizeTikTokEvent("comment", {
    user: { displayId: "viewer_1", nickname: "Viewer One" },
    content: "jawaban\u0000 benar"
  }, "host"), {
    type: "comment",
    username: "viewer_1",
    nickname: "Viewer One",
    comment: "jawaban benar"
  });
});

test("like events normalize count to a positive whole number", () => {
  assert.deepEqual(normalizeTikTokEvent("like", {
    user: { nickname: "Like Viewer" },
    count: 12.8
  }, "host"), {
    type: "like",
    nickname: "Like Viewer",
    count: 12
  });
  assert.equal(normalizeTikTokEvent("like", { count: 0 }, "host").count, 1);
});

test("gift events retain gift identity, repeat count, and nonnegative diamonds", () => {
  assert.deepEqual(normalizeTikTokEvent("gift", {
    user: { displayId: "gifter" },
    gift: { name: "Rose", diamondCount: 5 },
    repeatCount: 3
  }, "host"), {
    type: "gift",
    nickname: "gifter",
    gift: "Rose",
    count: 3,
    diamond_count: 5
  });
  assert.equal(normalizeTikTokEvent("gift", { gift: { diamondCount: -2 } }, "host").diamond_count, 0);
});

test("follow events use a safe viewer-name fallback", () => {
  assert.deepEqual(normalizeTikTokEvent("follow", {}, "live_host"), {
    type: "follow",
    nickname: "live_host"
  });
});

test("unknown event types are ignored", () => {
  assert.equal(normalizeTikTokEvent("unknown", {}, "host"), null);
});
