import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const names = [
  ["machinelearningmastery", "Machine Learning Mastery"],
  ["nexusml", "NexusML"],
  ["towardsai", "Towards AI"],
  ["huggingface", "Hugging Face"]
];

async function read(path) {
  return readFile(new URL(`../dist/${path}`, import.meta.url), "utf8").catch(() =>
    assert.fail(`dist/${path} is missing; run \`bun run build\` first`)
  );
}

// Visible publisher labels only: tag text, never URLs or structured data.
async function labels(path) {
  const html = await read(path);
  const tags = [...html.matchAll(/class="(?:publication-tag|sidebar-publication)"[^>]*>(?:<span>)?([^<]+)</g)];
  return tags.map((match) => match[1].trim());
}

test("search index uses publisher display names", async () => {
  const publications = new Set(JSON.parse(await read("search.json")).map((item) => item.publication));
  for (const [raw, display] of names) {
    assert.ok(publications.has(display), `search.json should list "${display}"`);
    assert.ok(!publications.has(raw), `search.json should not list the raw name "${raw}"`);
  }
});

test("category pages show publisher display names", async () => {
  const pages = {
    "pages/machine-learning-operations/index.html": names.slice(0, 2),
    "pages/data-science/index.html": names.slice(2, 3),
    "pages/artificial-intelligence/index.html": names.slice(3)
  };
  for (const [path, expected] of Object.entries(pages)) {
    const shown = await labels(path);
    for (const [raw, display] of expected) {
      assert.ok(shown.includes(display), `${path} should show the label "${display}"`);
      assert.ok(!shown.includes(raw), `${path} should not show the raw label "${raw}"`);
    }
  }
});

test("sidebar publication breakdown uses display names", async () => {
  const shown = await labels("index.html");
  for (const [, display] of names) {
    assert.ok(shown.includes(display), `sidebar should list "${display}"`);
  }
  assert.ok(!shown.some((label) => names.some(([raw]) => label === raw)), "sidebar should not list raw names");
});
