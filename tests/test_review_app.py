import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest
from review_app import export_grades, initial_grades


ROOT = Path(__file__).resolve().parents[1]


def test_review_retains_new_grade_when_switching_queries(tmp_path, monkeypatch):
    pool = {"queries": [
        {"id": "first", "query": "First test query", "judgments": {"p1": 3}, "candidates": [
            {"id": "p1", "title": "Test work", "text": "Original fixture one"},
            {"id": "p2", "title": "Test work", "text": "Original fixture two"},
        ]},
        {"id": "second", "query": "Second test query", "judgments": {}, "candidates": [
            {"id": "p3", "title": "Test work", "text": "Original fixture three"},
        ]},
    ]}
    path = tmp_path / "pool.json"
    path.write_text(json.dumps(pool), encoding="utf-8")
    monkeypatch.setenv("LOE_REVIEW_POOL", str(path))
    monkeypatch.delenv("LOE_REVIEW_DRAFT", raising=False)

    app = AppTest.from_file(str(ROOT / "review_app.py")).run()
    assert not app.exception
    assert app.selectbox[1].value == 3 and app.selectbox[2].value is None
    app.selectbox[2].set_value(0).run()
    assert not app.exception
    assert app.session_state["review_grades"]["first"] == {"p1": 3, "p2": 0}
    app.selectbox[0].set_value("second").run()
    assert app.selectbox[1].value is None
    app.selectbox[0].set_value("first").run()
    assert app.selectbox[2].value == 0
    assert any("2 of 3 candidates graded" in item.value for item in app.caption)
    assert any("2 of 2 candidates graded for this query" in item.value for item in app.caption)
    assert app.table[0].value["Remaining"].tolist() == [0, 1]
    app.checkbox[0].check().run()
    assert len(app.selectbox) == 1
    assert any("All candidates for this query are graded" in item.value for item in app.info)
    app.button[1].click().run()
    assert app.selectbox[0].value == "second"
    assert app.selectbox[1].value is None
    assert app.button[1].disabled


def test_review_resumes_only_matching_queries_and_passages(tmp_path, monkeypatch):
    pool = {"queries": [{"id": "q", "query": "Prompt", "judgments": {}, "candidates": [
        {"id": "p1", "title": "Fixture", "text": "Fixture one"},
    ]}]}
    draft = {"queries": [{"id": "q", "query": "Prompt", "judgments": {"p1": 2}}]}
    for name, data in [("pool", pool), ("draft", draft)]:
        (tmp_path / name).write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setenv("LOE_REVIEW_POOL", str(tmp_path / "pool"))
    monkeypatch.setenv("LOE_REVIEW_DRAFT", str(tmp_path / "draft"))
    app = AppTest.from_file(str(ROOT / "review_app.py")).run()
    assert not app.exception
    assert app.selectbox[1].value == 2
    draft["queries"][0]["judgments"] = {"old-passage": 2}
    (tmp_path / "draft").write_text(json.dumps(draft), encoding="utf-8")
    app.run()
    assert app.error and "unknown passage" in app.error[0].value


def test_export_can_be_resumed_and_contains_no_excerpt_text():
    pool = {"queries": [{"id": "q", "query": "Prompt", "judgments": {"p1": 3}, "candidates": [
        {"id": "p1", "title": "Fixture", "text": "Original excerpt one"},
        {"id": "p2", "title": "Fixture", "text": "Original excerpt two"},
    ]}]}
    exported = json.loads(export_grades(pool, initial_grades(pool)))
    assert exported == {"queries": [{"id": "q", "query": "Prompt", "judgments": {"p1": 3}}]}
    assert initial_grades(pool, exported) == {"q": {"p1": 3}}
    bound_pool = {**pool, "corpus_sha256": "original"}
    bound_draft = json.loads(export_grades(bound_pool, initial_grades(bound_pool)))
    assert bound_draft == {**exported, "corpus_sha256": "original"}
    assert initial_grades(bound_pool, bound_draft) == {"q": {"p1": 3}}
    assert initial_grades(bound_pool, exported) == {"q": {"p1": 3}}
    with pytest.raises(ValueError, match="same corpus"):
        initial_grades({**pool, "corpus_sha256": "other"}, bound_draft)


def test_merge_saved_judgments_updates_widgets_and_rejects_conflicts(tmp_path, monkeypatch):
    pool = {"queries": [{"id": "q", "query": "Prompt", "judgments": {"p1": 3}, "candidates": [
        {"id": pid, "title": "Fixture", "text": pid} for pid in ("p1", "p2", "p3")
    ]}]}
    path = tmp_path / "pool.json"
    path.write_text(json.dumps(pool), encoding="utf-8")
    monkeypatch.setenv("LOE_REVIEW_POOL", str(path))
    monkeypatch.delenv("LOE_REVIEW_DRAFT", raising=False)
    app = AppTest.from_file(str(ROOT / "review_app.py")).run()

    def merge(grades):
        draft = {"queries": [{"id": "q", "query": "Prompt", "judgments": grades}]}
        upload = ("judgments.json", json.dumps(draft).encode(), "application/json")
        app.file_uploader[0].set_value(upload).run()
        app.file_uploader[0].set_value(upload)
        app.button[0].click().run()
        assert not app.exception

    assert app.selectbox[2].value is None
    merge({"p1": 3, "p2": 0})
    assert app.success[0].value == "Grades added · 1"
    assert app.selectbox[2].value == 0
    merge({"p1": 3, "p2": 0})
    assert app.success[0].value == "Grades added · 0"
    merge({"p3": 2, "p1": 1})
    assert "conflicting grade" in app.error[0].value
    assert app.session_state["review_grades"] == {"q": {"p1": 3, "p2": 0}}
    assert app.selectbox[3].value is None
