import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const html = await readFile(new URL("../index.html", import.meta.url), "utf8");

test("every answer shown in all 60 categories has an Indonesian display label", () => {
  const categories = [...html.matchAll(/\\{n:"[^"]+",w:\\[([^\\]]+)\\]\\}/g)];
  assert.ok(categories.length >= 60, "expected the full category bank");
  const answers = new Set(categories.flatMap(([, words]) =>
    [...words.matchAll(/"([^"]+)"/g)].map(([, word]) => word)
  ));
  const dictionaries = [...html.matchAll(/const WORD_ID(?:_EXTRA)?=(\\{[^;]+\\});/g)]
    .map(([, json]) => JSON.parse(json));
  const translated = new Set(dictionaries.flatMap((dictionary) => Object.keys(dictionary)));
  const missing = [...answers].filter((answer) => !translated.has(answer));
  assert.deepEqual(missing, [], "untranslated answer labels remain");
});

test("demo answers are excluded from persistent global score writes", () => {
  assert.match(html, /function award\\(name,idx,source="live"\\)/);
  assert.match(html, /if\\(source==="live"\\)syncGlobalScore/);
  assert.match(html, /guess\\(g,n,"demo"\\)/);
});
