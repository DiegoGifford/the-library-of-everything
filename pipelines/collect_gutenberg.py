"""Collect a small Gutenberg metadata catalog; never downloads book text."""

import argparse
import csv
import json
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


API = "https://gutendex.com/books/"
FIELDS = ("id", "title", "authors", "publication_year", "author_birth_years", "languages", "subjects", "source_url", "metadata_source_url", "raw_metadata", "source_name", "rights_status", "retrieved_at")


def collect(limit):
    results, url = [], API
    while url and len(results) < limit:
        request = Request(url, headers={"User-Agent": "LibraryOfEverything/0.1 (metadata research project)"})
        with urlopen(request, timeout=30) as response:
            page = json.load(response)
        for book in page["results"]:
            if "en" not in book.get("languages", []):
                continue
            authors = book.get("authors", [])
            results.append({
                "id": f"pg-{book['id']}",
                "title": book["title"],
                "authors": "; ".join(a["name"] for a in authors),
                "publication_year": "",
                "author_birth_years": "; ".join(str(a["birth_year"]) for a in authors if a.get("birth_year")),
                "languages": "; ".join(book.get("languages", [])),
                "subjects": "; ".join(book.get("subjects", [])),
                "source_url": f"https://www.gutenberg.org/ebooks/{book['id']}",
                "metadata_source_url": f"https://gutendex.com/books/{book['id']}/",
                "raw_metadata": json.dumps(book, ensure_ascii=False, sort_keys=True),
                "source_name": "Project Gutenberg / Gutendex",
                "rights_status": "Verify jurisdiction and edition before reuse",
                "retrieved_at": time.strftime("%Y-%m-%d", time.gmtime()),
            })
            if len(results) == limit:
                break
        url = page.get("next")
        if url:
            time.sleep(0.25)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--output", type=Path, default=Path("data/processed/gutenberg_metadata.csv"))
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    try:
        rows = collect(args.limit)
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Metadata collection failed: {exc}") from exc
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} metadata records to {args.output}")


if __name__ == "__main__":
    main()
