"""Validate a catalog CSV and print a compact data-quality report."""

import argparse
import json
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from catalog import REQUIRED, validate_catalog


def audit(path):
    frame = pd.read_csv(path, keep_default_na=False)
    findings = issues(path)
    try:
        checked = validate_catalog(frame)
        unknown_years = int(checked["publication_year"].isna().sum())
    except ValueError:
        unknown_years = int(pd.to_numeric(frame.get("publication_year", pd.Series(dtype=str)), errors="coerce").isna().sum())
    completeness = {
        field: round(float(frame[field].astype(str).str.strip().ne("").mean()), 3)
        for field in REQUIRED if field in frame
    }
    return {
        "records": len(frame),
        "unique_ids": int(frame["id"].nunique()) if "id" in frame else 0,
        "unknown_publication_year": unknown_years,
        "rights_needing_review": sum(item["field"] == "rights_status" and item["issue"] == "manual review required" for item in findings),
        "issue_count": len(findings),
        "field_completeness": completeness,
    }


def issues(path):
    frame = pd.read_csv(path, keep_default_na=False)
    problems = []
    missing_columns = sorted(set(REQUIRED) - set(frame.columns))
    for field in missing_columns:
        problems.append({"row": 1, "id": "", "field": field, "issue": "missing column"})
    for index, row in frame.iterrows():
        for field in REQUIRED:
            if field == "publication_year":
                continue
            if field not in frame:
                continue
            if not str(row[field]).strip():
                problems.append({"row": index + 2, "id": row.get("id", ""), "field": field, "issue": "missing"})
        if any(term in str(row.get("rights_status", "")).lower() for term in ("verify", "review", "unknown")):
            problems.append({"row": index + 2, "id": row["id"], "field": "rights_status", "issue": "manual review required"})
    if "id" in frame:
        duplicated = frame[frame["id"].duplicated(keep=False)]
        for index, row in duplicated.iterrows():
            problems.append({"row": index + 2, "id": row["id"], "field": "id", "issue": "duplicate"})
    if "publication_year" not in frame:
        return problems
    raw_years = frame["publication_year"].fillna("").astype(str).str.strip()
    years = pd.to_numeric(frame["publication_year"], errors="coerce")
    for index in years[years.isna() & raw_years.ne("")].index:
        problems.append({"row": index + 2, "id": frame.loc[index, "id"], "field": "publication_year", "issue": "not numeric"})
    for index in years[years.notna() & ((years < 1) | (years > 2100))].index:
        problems.append({"row": index + 2, "id": frame.loc[index, "id"], "field": "publication_year", "issue": "out of range"})
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", nargs="?", type=Path, default=Path("data/sample/books.csv"))
    parser.add_argument("--issues", type=Path, help="also write row-level review issues as JSON")
    args = parser.parse_args()
    print(json.dumps(audit(args.catalog), indent=2))
    if args.issues:
        findings = issues(args.catalog)
        args.issues.parent.mkdir(parents=True, exist_ok=True)
        args.issues.write_text(json.dumps(findings, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {len(findings)} review issues to {args.issues}")


if __name__ == "__main__":
    main()
