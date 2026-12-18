import json
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

from pipelines.audit_catalog import audit, issues, source_manifest
from catalog import parse_catalog_csv


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data/sample/books.csv"


def test_sample_catalog_audit(tmp_path):
    from pathlib import Path
    import shutil

    source = Path(__file__).resolve().parents[1] / "data/sample/books.csv"
    target = tmp_path / "books.csv"
    shutil.copy(source, target)
    report = audit(target)
    assert report["records"] == 5
    assert report["unique_ids"] == 5
    assert report["unknown_publication_year"] == 0
    assert report["rights_needing_review"] == 5
    assert report["issue_count"] == 5
    assert report["error_count"] == 0
    assert report["publication_year_without_source"] == 0
    assert report["field_completeness"]["source_url"] == 1.0


def test_issue_report_flags_uncertain_rights_and_unknown_dates(tmp_path):
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / "data/sample/books.csv"
    frame = pd.read_csv(source, keep_default_na=False, dtype=str)
    frame.loc[0, "publication_year"] = ""
    frame.loc[0, "rights_status"] = "Verify jurisdiction"
    frame.to_csv(tmp_path / "check.csv", index=False)
    findings = issues(tmp_path / "check.csv")
    assert {item["issue"] for item in findings if item["field"] == "rights_status"} == {"manual review required"}
    assert not any(item["field"] == "publication_year" for item in findings)


def test_audit_reports_malformed_catalog_instead_of_crashing(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("id,title\n1,Example\n", encoding="utf-8")
    report = audit(path)
    assert report["issue_count"] > 0
    findings = issues(path)
    assert any(item["issue"] == "missing column" for item in findings)


def test_audit_distinguishes_errors_from_review_findings(tmp_path):
    frame = pd.read_csv(SAMPLE, keep_default_na=False, dtype=str).iloc[:2].copy()
    frame.loc[1, ["id", "title", "authors"]] = [" pg-1342 ", "PRIDE  AND PREJUDICE", "jane austen"]
    frame.loc[0, "retrieved_at"] = "2026-02-30"
    frame.loc[0, "source_url"] = "https://[broken"
    frame.loc[1, "publication_year"] = "1813.5"
    path = tmp_path / "catalog.csv"
    frame.to_csv(path, index=False)
    output = tmp_path / "issues.json"
    result = subprocess.run(
        [sys.executable, str(ROOT / "pipelines/audit_catalog.py"), str(path), "--issues", str(output)],
        capture_output=True, text=True,
    )
    assert result.returncode == 1, result.stderr
    summary = json.loads(result.stdout)
    assert summary["error_count"] == 5
    assert summary["unknown_publication_year"] == 0
    assert summary["duplicate_id_rows"] == 2
    assert summary["possible_duplicate_work_rows"] == 2
    errors = [item for item in json.loads(output.read_text()) if item["severity"] == "error"]
    assert {item["field"] for item in errors} == {"id", "retrieved_at", "source_url", "publication_year"}


@pytest.mark.parametrize("csv_text", ["id,id\n1,2\n", "id,title\n1,Book,Extra\n"])
def test_malformed_csv_is_rejected(csv_text):
    with pytest.raises(ValueError, match="Catalog"):
        parse_catalog_csv(csv_text)


def test_manifest_records_input_hash_and_metadata_only_state():
    data = SAMPLE.read_bytes()
    frame = parse_catalog_csv(data.decode("utf-8"))
    result = source_manifest(data, frame)
    assert result["catalog_sha256"] == sha256(data).hexdigest()
    first = result["records"][0]
    assert first["id"] == "pg-1342"
    assert first["publication_year_source_url"] == "https://janeaustens.house/object/pride-and-prejudice-first-edition/"
    assert first["text_status"] == "metadata_only"
    assert first["rights_status"].startswith("Unverified")
    assert "raw_metadata" not in first
    walden = next(record for record in result["records"] if record["id"] == "pg-205")
    assert "Civil Disobedience" in walden["source_note"]


def test_empty_catalog_has_json_safe_missingness(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text(SAMPLE.read_text().splitlines()[0] + "\n", encoding="utf-8")
    assert audit(path)["field_completeness"]["id"] is None
