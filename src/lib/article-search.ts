import type { SearchEntry } from "../types/content";

function normalize(value: string) {
  return value.toLowerCase().normalize("NFKD").replace(/\p{Mark}/gu, "")
    .replace(/[^\p{Letter}\p{Number}]+/gu, " ").trim();
}

export function prepareArticles(entries: SearchEntry[]) {
  return entries.map((entry) => ({
    entry,
    title: normalize(entry.title),
    metadata: normalize([entry.category, entry.publication, entry.content].join(" "))
  }));
}

interface SearchFilters {
  query?: string;
  category?: string;
  publication?: string;
}

export function searchArticles(articles: ReturnType<typeof prepareArticles>, filters: SearchFilters) {
  const query = normalize(filters.query ?? "");
  const terms = query.split(" ");
  const matches: { entry: SearchEntry; score: number }[] = [];

  for (const { entry, title, metadata } of articles) {
    if (filters.category && entry.category !== filters.category) continue;
    if (filters.publication && entry.publication !== filters.publication) continue;
    if (query && !terms.every((term) => title.includes(term) || metadata.includes(term))) continue;

    let score = 0;
    if (query) {
      if (title === query) score = 4;
      else if (title.startsWith(query)) score = 3;
      else if (title.includes(query)) score = 2;
      else if (terms.every((term) => title.includes(term))) score = 1;
    }
    matches.push({ entry, score });
  }

  return matches.sort((a, b) => b.score - a.score).map(({ entry }) => entry);
}
