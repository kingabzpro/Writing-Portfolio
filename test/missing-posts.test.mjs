import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const missing = [
  [
    "pages/data-science/index.html",
    "https://pub.towardsai.net/designing-a-promotional-strategy-for-alcoholic-drinks-in-russia-ec542c153004"
  ],
  [
    "pages/machine-learning-operations/index.html",
    "https://pub.towardsai.net/a-new-way-of-building-machine-learning-pipelines-54700ed1aded"
  ]
];

test("the two Towards AI posts missing at the 2026-12-26 audit are listed", async () => {
  for (const [path, url] of missing) {
    const html = await readFile(new URL(`../dist/${path}`, import.meta.url), "utf8").catch(() =>
      assert.fail(`dist/${path} is missing; run \`bun run build\` first`)
    );
    assert.ok(html.includes(`href="${url}"`), `${path} should link ${url}`);
  }
});
