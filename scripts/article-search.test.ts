import assert from "node:assert/strict";
import { test } from "node:test";
import { prepareArticles, searchArticles } from "../src/lib/article-search.ts";

const articles = prepareArticles([
  { title: "A guide to models", url: "/guide", category: "Fine Tuning", publication: "KDnuggets" },
  { title: "Fine-Tuning Gemma", url: "/gemma", category: "LLMs", publication: "DataCamp" },
  { title: "Fine Tuning with PyTorch", url: "/pytorch", category: "LLMs", publication: "KDnuggets" }
]);

test("matches punctuation variants and ranks title matches above category matches", () => {
  const expected = ["/gemma", "/pytorch", "/guide"];
  for (const query of ["fine tuning", "fine-tuning", "FINE–TUNING"]) {
    assert.deepEqual(searchArticles(articles, { query }).map(({ url }) => url), expected);
  }
});

test("combines topic and publication filters with a query or on their own", () => {
  const filters = { category: "LLMs", publication: "KDnuggets" };
  assert.deepEqual(searchArticles(articles, filters).map(({ url }) => url), ["/pytorch"]);
  assert.equal(searchArticles(articles, { ...filters, query: "Gemma" }).length, 0);
});
