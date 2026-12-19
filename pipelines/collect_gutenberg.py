"""Collect a small Gutenberg metadata catalog; never downloads book text."""

import argparse
import csv
from datetime import date
import json
from os import link
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


API = "https://gutendex.com/books/"
FIELDS = ("id", "title", "authors", "publication_year", "author_birth_years", "languages", "subjects", "source_url", "metadata_source_url", "raw_metadata", "source_name", "rights_status", "retrieved_at")


def normalize_book(book, retrieved_at):
    identifier = book["id"]
    authors = book.get("authors", [])
    return {
        "id": f"pg-{identifier}",
        "title": book["title"],
        "authors": "; ".join(author["name"] for author in authors),
        "publication_year": "",
        "author_birth_years": "; ".join(str(author["birth_year"]) for author in authors if author.get("birth_year")),
        "languages": "; ".join(book.get("languages", [])),
        "subjects": "; ".join(book.get("subjects", [])),
        "source_url": f"https://www.gutenberg.org/ebooks/{identifier}",
        "metadata_source_url": f"https://gutendex.com/books/{identifier}/",
        "raw_metadata": json.dumps(book, ensure_ascii=False, sort_keys=True),
        "source_name": "Project Gutenberg / Gutendex",
        "rights_status": "Unverified; jurisdiction and edition review required",
        "retrieved_at": retrieved_at,
    }


def collect(limit):
    results, url = [], API
    retrieved_at = time.strftime("%Y-%m-%d", time.gmtime())
    visited = set()
    while url and len(results) < limit:
        if url in visited:
            raise ValueError(f"Gutendex repeated a pagination URL: {url}")
        visited.add(url)
        request = Request(url, headers={"User-Agent": "LibraryOfEverything/0.1 (metadata research project)"})
        with urlopen(request, timeout=30) as response:
            page = json.load(response)
        for book in page["results"]:
            if "en" not in book.get("languages", []):
                continue
            results.append(normalize_book(book, retrieved_at))
            if len(results) == limit:
                break
        url = page.get("next")
        if url and len(results) < limit:
            time.sleep(0.25)
    return results


def replay_snapshot(path, limit=None):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if not {"id", "raw_metadata", "retrieved_at"} <= set(reader.fieldnames or []):
            raise ValueError("Snapshot needs id, raw_metadata, and retrieved_at columns")
        rows = []
        for row in reader:
            if limit is not None and len(rows) >= limit:
                break
            try:
                book = json.loads(row["raw_metadata"])
                recorded_date = row["retrieved_at"]
                if date.fromisoformat(recorded_date).isoformat() != recorded_date:
                    raise ValueError("expected a YYYY-MM-DD date")
                normalized = normalize_book(book, recorded_date)
                if normalized["id"] != row["id"] or "en" not in book.get("languages", []):
                    raise ValueError("source ID or language does not match an English Gutenberg record")
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                raise ValueError(f"Snapshot row ending at CSV line {reader.line_num}: {exc}") from exc
            rows.append(normalized)
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="maximum records (default: 100 live, all during replay)")
    parser.add_argument("--from-snapshot", type=Path, help="rebuild from collector CSV without connecting to Gutendex")
    parser.add_argument("--output", type=Path, required=True, help="path to a new CSV file")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.from_snapshot and args.output.resolve() == args.from_snapshot.resolve():
        parser.error("snapshot replay requires a separate --output file")
    output = args.output
    if output.exists() or output.is_symlink():
        parser.error(f"output already exists: {output}")
    try:
        if args.from_snapshot:
            rows = replay_snapshot(args.from_snapshot, args.limit)
        else:
            rows = collect(args.limit or 100)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=output.parent) as staging:
            staged = Path(staging) / "catalog.csv"
            with staged.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS)
                writer.writeheader()
                writer.writerows(rows)
            link(staged, output)
    except (OSError, ValueError, csv.Error, TypeError, KeyError) as exc:
        raise SystemExit(f"Metadata collection failed: {exc}") from exc
    print(f"Wrote {len(rows)} metadata records to {output}")


if __name__ == "__main__":
    main()
