import json
import os
import re
import argparse
from pathlib import Path
from typing import Dict, List
from datetime import date
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
PAGES_DIR = ROOT / "pages"
PUBLIC_DIR = ROOT / "public"
SEARCH_JSON = PUBLIC_DIR / "search.json"
DATA_DIR = PUBLIC_DIR / "assets" / "data"
LATEST_JSON = DATA_DIR / "latest.json"

PUBLICATION_NAMES = {
    "analyticsvidhya": "Analytics Vidhya",
    "datacamp": "DataCamp",
    "firecrawl": "Firecrawl",
    "freecodecamp": "freeCodeCamp",
    "github": "GitHub",
    "google": "Google",
    "huggingface": "Hugging Face",
    "ibm": "IBM",
    "kdnuggets": "KDnuggets",
    "linkedin": "LinkedIn",
    "machinelearningmastery": "Machine Learning Mastery",
    "medium": "Medium",
    "microsoft": "Microsoft",
    "nexusml": "NexusML",
    "nvidia": "NVIDIA",
    "olostep": "Olostep",
    "openai": "OpenAI",
    "statology": "Statology",
    "towardsai": "Towards AI",
    "towardsdatascience": "Towards Data Science",
}


def extract_publication(url: str) -> str:
    """Create a readable publication name from an article URL."""
    hostname = urlparse(url).hostname or ""
    hostname = hostname.lower().removeprefix("www.")
    if not hostname:
        return "External"

    parts = hostname.split(".")
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "net"}:
        domain = parts[-3]
    elif len(parts) >= 2:
        domain = parts[-2]
    else:
        domain = parts[0]

    return PUBLICATION_NAMES.get(domain, domain.replace("-", " ").title())


def extract_articles_from_md(file_path: Path) -> List[Dict]:
    """Extract article titles and links from a markdown file.
    Returns a list of {title, url, category, publication} dicts for each outbound link.
    """
    try:
        content = file_path.read_text(encoding="utf-8")

        # Extract category from the first H1; default to filename stem
        m = re.search(r"^#\s+(.*?)\s*$", content, re.MULTILINE)
        category = m.group(1) if m else file_path.stem

        # Extract articles: list items formatted as - [text](url)
        article_matches = re.findall(r"-\s*\[(.*?)\]\((https?://[^)\s]+)\)", content)

        articles: List[Dict] = []
        for title, url in article_matches:
            clean_url = url.strip()
            articles.append({
                "title": title.strip(),
                "url": clean_url,
                "category": category.strip(),
                "publication": extract_publication(clean_url),
            })
        return articles
    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return []


def build_search_index() -> List[Dict]:
    """Generate consolidated search data from all markdown files in pages/"""
    search_data: List[Dict] = []
    if PAGES_DIR.exists():
        for filename in os.listdir(PAGES_DIR):
            if filename.endswith(".md"):
                file_path = PAGES_DIR / filename
                search_data.extend(extract_articles_from_md(file_path))
    search_data.sort(key=lambda x: x.get("title", ""))
    return search_data


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_latest(path: Path) -> List[Dict]:
    """Read an explicitly curated feed using publisher dates and cover images."""
    entries = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(entries, list) or not 1 <= len(entries) <= 3:
        raise ValueError("Expected one to three latest posts.")

    urls = set()
    for entry in entries:
        fields = ("title", "url", "date", "publication", "imageUrl")
        if not isinstance(entry, dict) or any(
            not isinstance(entry.get(field), str) or not entry[field].strip()
            for field in fields
        ):
            raise ValueError("Each post needs a title, URL, publication date, publication, and cover image.")

        url = urlparse(entry["url"])
        if url.scheme not in {"http", "https"} or not url.hostname or entry["url"] in urls:
            raise ValueError(f"Invalid or duplicate article URL: {entry['url']}")
        urls.add(entry["url"])
        date.fromisoformat(entry["date"])

        image = urlparse(entry["imageUrl"])
        if image.scheme == "https" and image.hostname:
            continue
        if not image.scheme and not image.netloc and image.path.startswith("/"):
            cover = (PUBLIC_DIR / image.path.lstrip("/")).resolve()
            if cover.is_relative_to(PUBLIC_DIR) and cover.is_file():
                continue
        raise ValueError(f"Invalid or missing cover image: {entry['imageUrl']}")

    return sorted(entries, key=lambda entry: date.fromisoformat(entry["date"]), reverse=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate the search index and optionally refresh Latest Posts.")
    latest_args = parser.add_mutually_exclusive_group()
    latest_args.add_argument(
        "--latest-input",
        type=Path,
        help="Write Latest Posts from a JSON list with publisher dates and featured images.",
    )
    latest_args.add_argument(
        "--skip-latest",
        action="store_true",
        help="Only regenerate search.json, which is also the default.",
    )
    args = parser.parse_args()
    latest = None
    if args.latest_input:
        try:
            latest = load_latest(args.latest_input)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))

    search_data = build_search_index()
    write_json(SEARCH_JSON, search_data)
    print(f"Wrote {SEARCH_JSON} with {len(search_data)} items")

    if latest is None:
        print(f"Preserved {LATEST_JSON}")
    else:
        write_json(LATEST_JSON, latest)
        print(f"Wrote {LATEST_JSON} with {len(latest)} items")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
