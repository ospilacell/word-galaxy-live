function cleanText(value, max) {
  return String(value ?? "").replace(/[\\u0000-\\u001f\\u007f]/g, "").slice(0, max);
}

function positiveCount(value) {
  const count = Math.floor(Number(value));
  return Number.isFinite(count) && count > 0 ? count : 1;
}

/**
 * Convert TikTokLive connector payloads into the small, stable event contract
 * consumed by the browser game. Kept pure so each event can be tested offline.
 */
export function normalizeTikTokEvent(kind, event = {}, hostUsername = "") {
  const user = event.user ?? {};
  const nickname = cleanText(user.nickname || user.displayId || hostUsername, 60);

  switch (kind) {
    case "comment":
      return {
        type: "comment",
        username: cleanText(user.displayId || hostUsername, 50),
        nickname,
        comment: cleanText(event.content, 500)
      };
    case "like":
      return {
        type: "like",
        nickname,
        count: positiveCount(event.count)
      };
    case "gift":
      return {
        type: "gift",
        nickname,
        gift: cleanText(event.gift?.name || event.giftId || "Gift", 80),
        count: positiveCount(event.repeatCount),
        diamond_count: Math.max(0, Math.floor(Number(event.gift?.diamondCount) || 0))
      };
    case "follow":
      return { type: "follow", nickname };
    default:
      return null;
  }
}
