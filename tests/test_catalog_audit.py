import pandas as pd

from pipelines.audit_catalog import audit, issues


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
