import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const html = await readFile(new URL("../index.html", import.meta.url), "utf8");

test("all answers in the category bank have Indonesian display labels", () => {
  const categories = [...html.matchAll(/\{n:"[^"]+",w:\[([^\]]+)\]\}/g)];
  assert.ok(categories.length >= 60, "expected the complete category bank");
  const answers = new Set(categories.flatMap(([, words]) =>
    [...words.matchAll(/"([^"]+)"/g)].map(([, word]) => word)
  ));
  const dictionaries = [...html.matchAll(/const WORD_ID(?:_EXTRA)?=(\{[^;]+\});/g)]
    .map(([, json]) => JSON.parse(json));
  const translated = new Set(dictionaries.flatMap((dictionary) => Object.keys(dictionary)));
  const missing = [...answers].filter((answer) => !translated.has(answer));
  assert.deepEqual(missing, [], "untranslated answer labels remain");
});

test("demo answers never write to the persistent global leaderboard", () => {
  assert.match(html, /function award\(name,idx,source="live"\)/);
  assert.match(html, /if\(source==="live"\)syncGlobalScore/);
  assert.match(html, /guess\(g,n,"demo"\)/);
});

test("local reset clears only browser scores and leaves global API untouched", () => {
  assert.match(html, /scores=\{\};saveScores\(\);rank\(\)/);
  assert.match(html, /Skor simulasi lokal berhasil diatur ulang/);
  assert.match(html, /Skor LIVE pada papan global tidak akan terhapus/);
});

test("repeated LIVE gifts reveal letters according to their repeat count", () => {
  assert.match(html, /giftCount=Math\.min\(80,Math\.max\(1,Math\.floor\(Number\(d\.count\)\|\|1\)\)\)/);
  assert.match(html, /while\(revealed<giftCount&&revealOne\(\)\)revealed\+\+/);
});

test("TikTok like bursts are capped before triggering letter reveals", () => {
  assert.match(html, /delta=Math\.min\(500,Math\.max\(1,Math\.floor\(Number\(d\.count\)\|\|1\)\)\)/);
});
