import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const html = await readFile(new URL("../dist/index.html", import.meta.url), "utf8").catch(() =>
  assert.fail("dist/index.html is missing; run `bun run build` first")
);
const footer = html.match(/<footer[\s>][\s\S]*?<\/footer>/)?.[0] ?? assert.fail("homepage has no footer");
// Mirror browser text rendering: closing block tags become spaces, other tags vanish.
const text = footer
  .replace(/<\/(?:p|div|footer|section|li|h[1-6])>/g, " ")
  .replace(/<[^>]+>/g, "")
  .replace(/\s+/g, " ");

function shows(source, pattern) {
  assert.ok(pattern.test(source), `homepage footer should match ${pattern}`);
}

test("homepage footer states the audit date", () => {
  shows(text, /Audited on December 26, 2026/);
  // The badge is a flex container, so its text must sit in one element to keep normal word spacing.
  shows(footer, /<\/span><span[^>]*>Audited on <time datetime="2026-12-26"/);
});

test("homepage footer states the 2027 copyright and CC BY license", () => {
  shows(text, /© 2027 Abid Ali Awan · Licensed under CC BY 4\.0/);
  shows(
    footer,
    /href="https:\/\/creativecommons\.org\/licenses\/by\/4\.0\/" target="_blank" rel="license noopener noreferrer"/
  );
});
