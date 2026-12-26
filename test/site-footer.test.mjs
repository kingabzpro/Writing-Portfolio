import assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import test from "node:test";

const dist = new URL("../dist/", import.meta.url);
const pageEntries = await readdir(new URL("pages/", dist), { withFileTypes: true });
const categoryRoutes = pageEntries.filter((entry) => entry.isDirectory());
assert.ok(categoryRoutes.length > 0, "Build the site before running the footer tests");

for (const file of ["index.html", ...categoryRoutes.map(({ name }) => `pages/${name}/index.html`)]) {
  test(`${file} renders website metadata and shows the audit only on the homepage`, async () => {
    const html = await readFile(new URL(file, dist), "utf8");
    assert.doesNotMatch(html, /<footer[\s>]/i);
    if (file === "index.html") {
      assert.equal((html.match(/id="audit-pill"/g) ?? []).length, 1);
      assert.match(html, /<section class="cta-section"[^>]*>\s*<div class="cta-heading"[^>]*>\s*<h2[^>]*>Stay Updated<\/h2>\s*<button id="audit-pill" class="cta-audit"[^>]*aria-label="Audited on December 26, 2026"/);
      assert.match(html, /id="audit-tooltip"[^>]*>\s*<strong[^>]*>Audited on <time datetime="2026-12-26">December 26, 2026<\/time><\/strong>\s*Audited by Codex using Olostep’s web search and web scraping MCP\.\s*<\/div>/);
    } else {
      assert.doesNotMatch(html, /id="audit-(?:pill|tooltip)"|Audited by Codex/);
    }

    const website = Array.from(html.matchAll(/<script type="application\/ld\+json">([^<]+)<\/script>/g), ([, json]) =>
      JSON.parse(json)
    ).find((item) => item["@type"] === "WebSite");
    assert.equal(website?.copyrightYear, 2027);
    assert.equal(website?.dateModified, "2026-12-26");
  });
}
