"""Inspect catalog quality and write row-level review findings."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from catalog import REQUIRED, catalog_errors, parse_catalog_csv, validate_catalog


def inspect_catalog(frame):
    values = frame.astype("string").fillna("").apply(lambda column: column.str.strip())
    errors = catalog_errors(frame)
    findings = [{"severity": "error", **item} for item in errors]
    ids = values.get("id", pd.Series("", index=values.index, dtype=str))
    rights = values.get("rights_status", pd.Series("", index=values.index, dtype=str))
    pending = rights.eq("") | rights.str.contains(r"unverified|verify|review|unknown|pending", case=False)
    for row, (needs_review, identifier) in enumerate(zip(pending & rights.ne(""), ids), start=2):
        if needs_review:
            findings.append({
                "severity": "review", "row": row, "id": identifier,
                "field": "rights_status", "issue": "manual review required",
            })
    # Title and author matching can suggest editions for review, but cannot establish identity.
    possible_duplicates = pd.Series(False, index=values.index)
    if {"title", "authors"} <= set(values.columns):
        names = values[["title", "authors"]].apply(
            lambda column: column.str.normalize("NFKC").str.casefold().str.replace(r"\s+", " ", regex=True)
        )
        possible_duplicates = names.ne("").all(axis=1) & names.duplicated(keep=False)
        for row, (duplicate, identifier) in enumerate(zip(possible_duplicates, ids), start=2):
            if duplicate:
                findings.append({
                    "severity": "review", "row": row, "id": identifier,
                    "field": "title", "issue": "possible duplicate title and authors",
                })
    publication_years = values.get("publication_year", pd.Series("", index=values.index, dtype=str))
    year_sources = values.get("publication_year_source_url", pd.Series("", index=values.index, dtype=str))
    return {
        "records": len(frame),
        "unique_ids": int(ids[ids.ne("")].nunique()),
        "duplicate_id_rows": int((ids.ne("") & ids.duplicated(keep=False)).sum()),
        "possible_duplicate_work_rows": int(possible_duplicates.sum()),
        "unknown_publication_year": int(publication_years.eq("").sum()),
        "publication_year_without_source": int((publication_years.ne("") & year_sources.eq("")).sum()),
        "rights_needing_review": int(pending.sum()),
        "error_count": len(errors),
        "issue_count": len(findings),
        "field_completeness": {
            field: round(float(values[field].ne("").mean()), 3) if len(values) else None
            for field in REQUIRED if field in values
        },
    }, findings


def _inspect_file(path):
    return inspect_catalog(parse_catalog_csv(Path(path).read_text(encoding="utf-8")))


def audit(path):
    return _inspect_file(path)[0]


def issues(path):
    return _inspect_file(path)[1]


def source_manifest(data, frame):
    checked = validate_catalog(frame)
    fields = ("id", "source_name", "source_url", "metadata_source_url", "retrieved_at", "rights_status")
    records = []
    for row in checked.to_dict("records"):
        year = row["publication_year"]
        records.append({
            **{field: row[field] for field in fields},
            "publication_year": int(year) if pd.notna(year) else None,
            "publication_year_source_url": row.get("publication_year_source_url") or None,
            "source_note": row.get("source_note") or None,
            "text_status": "metadata_only",
        })
    return {"schema_version": 1, "catalog_sha256": sha256(data).hexdigest(), "records": records}


def _write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", nargs="?", type=Path, default=Path("data/sample/books.csv"))
    parser.add_argument("--issues", type=Path, help="write row-level review issues as JSON")
    parser.add_argument("--manifest", type=Path, help="write a metadata-only source manifest for a valid catalog")
    args = parser.parse_args()
    paths = [path.resolve() for path in (args.catalog, args.issues, args.manifest) if path is not None]
    if len(paths) != len(set(paths)):
        parser.error("catalog, issues and manifest paths must be distinct")
    try:
        data = args.catalog.read_bytes()
        frame = parse_catalog_csv(data.decode("utf-8"))
        summary, findings = inspect_catalog(frame)
        print(json.dumps(summary, indent=2, allow_nan=False))
        if args.issues:
            _write_json(args.issues, findings)
            print(f"Wrote {len(findings)} findings to {args.issues}", file=sys.stderr)
        if args.manifest and not summary["error_count"]:
            _write_json(args.manifest, source_manifest(data, frame))
    except (ValueError, csv.Error, OSError) as exc:
        raise SystemExit(f"Catalog audit failed: {exc}") from exc
    if summary["error_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
