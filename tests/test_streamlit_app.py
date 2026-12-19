import csv
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from unittest.mock import Mock

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def catalog(tmp_path):
    copyfile(ROOT / "app.py", tmp_path / "app.py")
    path = tmp_path / "data/sample/books.csv"
    path.parent.mkdir(parents=True)
    with (ROOT / "data/sample/books.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        books = list(reader)

    def render(rows):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        app = AppTest.from_file(str(tmp_path / "app.py")).run()
        assert not app.exception
        return app

    return books, render


def test_empty_catalog(catalog):
    _, render = catalog
    app = render([])
    assert any("The catalog is empty" in item.value for item in app.warning)
    assert not app.dataframe
    assert not app.selectbox
    assert not app.get("plotly_chart")


def test_undated_catalog(catalog):
    books, render = catalog
    app = render([dict(books[0], publication_year="")])
    assert app.dataframe[0].value["title"].tolist() == [books[0]["title"]]
    assert any("Publication year unknown" in item.value for item in app.markdown)
    assert not app.slider
    assert not app.get("plotly_chart")


def test_single_known_year_and_subject_filter(catalog):
    books, render = catalog
    app = render([books[0], dict(books[1], publication_year="")])
    assert not app.slider
    assert len(app.get("plotly_chart")) == 1
    app.multiselect[0].set_value(["imagination"]).run()
    assert not app.exception
    assert app.dataframe[0].value["title"].tolist() == [books[1]["title"]]
    assert not app.get("plotly_chart")


def test_same_title_records_keep_distinct_profiles(catalog):
    books, render = catalog
    app = render([books[0], dict(books[1], title=books[0]["title"])])
    chooser = app.selectbox[0]
    assert chooser.options == [
        "Pride and Prejudice · Jane Austen (pg-1342)",
        "Pride and Prejudice · Lewis Carroll (pg-11)",
    ]
    chooser.set_value("pg-11").run()
    assert not app.exception
    assert any("Lewis Carroll" in item.value and "1865" in item.value for item in app.markdown)


def test_opt_in_local_search_displays_a_passage(catalog, monkeypatch, tmp_path):
    _, render = catalog
    text = "A river runs past the reeds."
    corpus = tmp_path / "local-corpus.json"
    corpus.write_text(json.dumps({
        "schema_version": 1,
        "documents": [{
            "id": "local-fixture",
            "title": "Local fixture",
            "text": text,
            "passages": [{"id": "one", "start": 2, "end": len(text)}],
        }],
    }), encoding="utf-8")
    monkeypatch.setenv("LOE_TEXT_CORPUS", str(corpus))
    app = render([])
    app.text_input[0].set_value("reeds")
    app.button[0].click().run()
    assert not app.exception
    assert [item.value for item in app.text] == [text[2:]]
    assert any("Matched words: reeds" in item.value for item in app.caption)

    app.text_input[0].set_value("volcanoes")
    app.button[0].click().run()
    assert not app.text
    assert any("No passages" in item.value for item in app.info)

    corpus.write_text(corpus.read_text().replace("reeds", "roses"), encoding="utf-8")
    app.text_input[0].set_value("roses")
    app.button[0].click().run()
    assert not app.exception
    assert [item.value for item in app.text] == [text[2:].replace("reeds", "roses")]


def test_opt_in_atlas_filters_editions_and_keeps_full_vector_neighbors(catalog, monkeypatch, tmp_path):
    _, render = catalog
    path = tmp_path / "atlas.json"
    path.write_text(json.dumps({
        "schema_version": 1, "neighbor_retention": .75, "classical_neighbor_retention": .5, "neighbors_k": 1,
        "editions": [
            {
                "id": identifier, "title": title, "x": i, "y": 0,
                "passage_count": 3, "neighbors_retained": 1,
                "source": "https://example.org/work", "rights_basis": "Test fixture",
                "neighbors": [{"id": neighbor, "cosine": .8}],
            }
            for i, (identifier, title, neighbor) in enumerate([
                ("a", "River studies", "b"), ("b", "Case studies", "a"),
            ])
        ],
    }), encoding="utf-8")
    monkeypatch.setenv("LOE_ATLAS", str(path))
    app = render([])
    assert len(app.get("plotly_chart")) == 1
    assert any("retains 75%" in item.value and "Classical scaling retains 50%" in item.value for item in app.caption)
    assert app.selectbox(key="atlas_edition").value == "a"
    assert "Case studies" in app.table[0].value.to_string()
    app.text_input(key="atlas_filter").set_value("case").run()
    assert not app.exception
    assert app.selectbox(key="atlas_edition").value == "b"
    assert "River studies" in app.table[0].value.to_string()


@pytest.fixture
def comparison_atlas(monkeypatch, tmp_path):
    path = tmp_path / "atlas.json"
    atlas = {
        "schema_version": 1, "neighbor_retention": .5, "neighbors_k": 1,
        "editions": [
            {
                "id": key, "title": title, "x": i, "y": 0,
                "passage_count": 3, "neighbors_retained": i,
                "source": "https://example.org/work", "rights_basis": "Test fixture",
                "neighbors": [{"id": neighbor, "cosine": .8}],
            }
            for i, (key, title, neighbor) in enumerate([
                ("a", "River studies", "b"), ("b", "Case studies", "a"),
            ])
        ],
        "umap": {"seed": 0, "points": {
            "a": {"x": 5, "y": 6, "neighbors_retained": 1},
            "b": {"x": 8, "y": 9, "neighbors_retained": 1},
        }},
    }
    path.write_text(json.dumps(atlas), encoding="utf-8")
    monkeypatch.setenv("LOE_ATLAS", str(path))
    return path, atlas


def test_atlas_switches_layouts_with_one_edition_selection(catalog, comparison_atlas):
    _, render = catalog
    path, atlas = comparison_atlas
    app = render([])

    def charts():
        return [json.loads(chart.proto.spec)["data"][0] for chart in app.get("plotly_chart")]

    assert app.radio(key="atlas_view").value == "MDS"
    assert [chart["x"] for chart in charts()] == [[0, 1]]
    app.radio(key="atlas_view").set_value("Side by side").run()
    assert not app.exception
    assert [chart["x"] for chart in charts()] == [[0, 1], [5, 8]]
    assert all(chart["customdata"] == ["a", "b"] for chart in charts())
    assert any("MDS 0/1 · UMAP 1/1" in item.value for item in app.caption)
    app.selectbox(key="atlas_edition").set_value("b").run()
    assert all(chart["marker"]["size"] == [11, 16] for chart in charts())
    for view, x in [("UMAP", [5, 8]), ("MDS", [0, 1])]:
        app.radio(key="atlas_view").set_value(view).run()
        assert app.selectbox(key="atlas_edition").value == "b"
        assert [chart["x"] for chart in charts()] == [x]
    app.radio(key="atlas_view").set_value("Side by side").run()
    app.text_input(key="atlas_filter").set_value("river").run()
    assert not app.exception
    assert app.selectbox(key="atlas_edition").value == "a"
    assert all(chart["customdata"] == ["a"] for chart in charts())
    assert "Case studies" in app.table[0].value.to_string()

    del atlas["umap"]["points"]["b"]
    path.write_text(json.dumps(atlas), encoding="utf-8")
    app.run()
    assert not app.exception
    assert any("one valid UMAP point per atlas edition" in item.value for item in app.error)


def test_atlas_reader_review_saves_only_submitted_feedback(catalog, comparison_atlas, monkeypatch, tmp_path):
    _, render = catalog
    atlas_path, _ = comparison_atlas
    feedback_dir = tmp_path / "feedback"
    monkeypatch.setattr("atlas_view.ATLAS_FEEDBACK_DIR", feedback_dir)
    app = render([])

    def submit():
        next(button for button in app.button if button.label == "Save feedback locally").click().run()
        assert not app.exception

    assert "Case studies" in app.table[1].value.to_string()
    assert any("No feedback saved for this atlas export yet." == item.value for item in app.info)
    submit()
    assert any("Choose a response or enter a note" in item.value for item in app.warning)
    assert not feedback_dir.exists()

    app.radio(key="atlas_view").set_value("Side by side").run()
    app.radio[1].set_value("UMAP")
    app.radio[2].set_value("About the same")
    app.text_area[0].set_value(" The test reader found the neighbors easier to compare. ")
    submit()
    assert any("Saved feedback to" in item.value for item in app.success)
    assert any("Saved responses for this atlas export · 1" == item.value for item in app.caption)
    saved, = feedback_dir.glob("*.json")
    first = saved.read_bytes()
    record = json.loads(first)
    assert record["atlas_sha256"] == sha256(atlas_path.read_bytes()).hexdigest()
    assert record["edition_id"] == "a"
    assert record["edition_title"] == "River studies"
    assert record["neighborhood_preference"] == "UMAP"
    assert record["exploration_preference"] == "About the same"
    assert record["notes"] == "The test reader found the neighbors easier to compare."

    app.selectbox(key="atlas_edition").set_value("b").run()
    assert list(feedback_dir.glob("*.json")) == [saved]
    assert app.radio[1].value is None and app.radio[2].value is None
    assert app.text_area[0].value == ""
    app.text_area[0].set_value("A separate note for the second edition.")
    submit()
    records = [json.loads(path.read_bytes()) for path in feedback_dir.glob("*.json")]
    assert {record["edition_id"] for record in records} == {"a", "b"}
    assert len(records) == 2 and saved.read_bytes() == first


def test_atlas_feedback_summary_counts_current_export_and_reads_notes(catalog, comparison_atlas, monkeypatch, tmp_path):
    _, render = catalog
    atlas_path, _ = comparison_atlas
    feedback_dir = tmp_path / "feedback"
    feedback_dir.mkdir()
    monkeypatch.setattr("atlas_view.ATLAS_FEEDBACK_DIR", feedback_dir)
    download = Mock(wraps=st.download_button)
    monkeypatch.setattr("atlas_view.st.download_button", download)
    app = render([])
    empty_report = json.loads(download.call_args.args[1])
    assert empty_report["response_count"] == 0
    assert empty_report["notes_by_edition"] == {}
    assert all(sum(counts.values()) == 0 for counts in empty_report["preference_counts"].values())

    base = {
        "schema_version": 1,
        "atlas_sha256": sha256(atlas_path.read_bytes()).hexdigest(),
        "edition_id": "a",
        "saved_at": "2026-12-18T10:00:00+00:00",
        "neighborhood_preference": "MDS",
        "exploration_preference": "UMAP",
        "notes": "An earlier note.",
    }
    entries = {
        "a": base,
        "b": dict(base, edition_id="b", saved_at="2026-12-18T11:00:00+00:00",
                  neighborhood_preference="UMAP", exploration_preference="MDS", notes="<b>A later note.</b>"),
        "note-only": dict(base, saved_at="2026-12-18T10:30:00+00:00",
                          neighborhood_preference=None, exploration_preference=None, notes="A note without a vote."),
        "copy-of-a": dict(base, saved_at="2026-12-18T05:00:00-05:00", edition_title="Old title"),
        "other-export": dict(base, atlas_sha256="0" * 64, notes="A different export."),
        "invalid-choice": dict(base, exploration_preference="Unknown layout"),
    }
    for name, record in entries.items():
        (feedback_dir / f"{name}.json").write_text(json.dumps(record), encoding="utf-8")
    (feedback_dir / "unreadable.json").write_text("[", encoding="utf-8")

    app.run()
    assert not app.exception
    table = app.table[-1].value.set_index("Response")
    assert table.loc[["MDS", "UMAP", "Skipped"]].values.tolist() == [[1, 1], [1, 1], [1, 1]]
    assert table.sum().tolist() == [3, 3]
    assert any("Feedback files skipped · 2 unreadable or invalid" == item.value for item in app.warning)
    assert [item.value for item in app.text][-3:] == [
        "<b>A later note.</b>", "A note without a vote.", "An earlier note.",
    ]
    assert any("Case studies · 2026-12-18 11:00 UTC" == item.value for item in app.caption)

    assert download.call_args.args[0] == "Download feedback summary"
    assert download.call_args.kwargs["file_name"] == "atlas_reader_feedback_summary.json"
    report = json.loads(download.call_args.args[1])
    assert report == {
        "schema_version": 1, "atlas_sha256": base["atlas_sha256"], "response_count": 3, "skipped_file_count": 2,
        "preference_counts": {
            "neighborhood_preference": table["Neighbor usefulness"].to_dict(),
            "exploration_preference": table["Ease of exploration"].to_dict(),
        },
        "notes_by_edition": {
            "a": {"edition_title": "River studies", "notes": [
                {"saved_at": entries["note-only"]["saved_at"], "text": entries["note-only"]["notes"]},
                {"saved_at": base["saved_at"], "text": base["notes"]},
            ]},
            "b": {"edition_title": "Case studies", "notes": [
                {"saved_at": entries["b"]["saved_at"], "text": entries["b"]["notes"]},
            ]},
        },
    }
    app.text_input(key="atlas_filter").set_value("no matching edition").run()
    assert not app.exception
    assert app.table[0].value.set_index("Response").equals(table)
    assert json.loads(download.call_args.args[1]) == report


def test_atlas_import_merges_individual_reviews_once(catalog, comparison_atlas, monkeypatch, tmp_path):
    _, render = catalog
    atlas_path, _ = comparison_atlas
    atlas_digest = sha256(atlas_path.read_bytes()).hexdigest()
    feedback_dir = tmp_path / "feedback"
    feedback_dir.mkdir()
    monkeypatch.setattr("atlas_view.ATLAS_FEEDBACK_DIR", feedback_dir)
    original = {
        "schema_version": 1, "atlas_sha256": atlas_digest, "edition_id": "a", "edition_title": "River studies",
        "saved_at": "2026-12-18T10:00:00+00:00", "neighborhood_preference": "MDS",
        "exploration_preference": "UMAP", "notes": "Original reader's note.",
    }
    existing = feedback_dir / "existing.json"
    original_bytes = json.dumps(original, indent=4).encode()
    existing.write_bytes(original_bytes)
    new = dict(original, edition_id="b", edition_title="Case studies", saved_at="2026-12-18T11:00:00+00:00",
               neighborhood_preference="UMAP", exploration_preference="MDS", notes="Imported reader's note.")
    batch = [
        ("renamed-original.json", original),
        ("new.json", new),
        ("second-copy.json", dict(new, saved_at="2026-12-18T06:00:00-05:00", edition_title="A variant title")),
        ("independent.json", dict(new, saved_at="2026-12-18T11:00:00.000001+00:00")),
        ("foreign.json", dict(new, atlas_sha256="0" * 64)),
        ("aggregate.json", {"schema_version": 1, "atlas_sha256": atlas_digest, "response_count": 5}),
    ]
    uploads = [(name, json.dumps(record).encode(), "application/json") for name, record in batch]
    uploads.append(("malformed.json", b"[", "application/json"))
    app = render([])
    app.file_uploader[0].set_value(uploads).run()
    assert list(feedback_dir.glob("*.json")) == [existing]

    def submit():
        app.file_uploader[0].set_value(uploads)
        next(button for button in app.button if button.label == "Import feedback").click().run()
        assert not app.exception

    submit()
    assert "Import results · 2 added · 2 already saved · 3 rejected" in [item.value for item in app.info]
    assert any("feedback belongs to a different atlas export" in item.value for item in app.text)
    assert any("expected an individual saved feedback record" in item.value for item in app.text)
    assert any("malformed.json" in item.value for item in app.text)
    expected = [[1, 2], [2, 1]]
    assert app.table[-1].value.set_index("Response").loc[["MDS", "UMAP"]].values.tolist() == expected
    assert len(list(feedback_dir.glob("*.json"))) == 3
    assert existing.read_bytes() == original_bytes

    app = render([])
    submit()
    assert "Import results · 0 added · 4 already saved · 3 rejected" in [item.value for item in app.info]
    assert app.table[-1].value.set_index("Response").loc[["MDS", "UMAP"]].values.tolist() == expected
    assert len(list(feedback_dir.glob("*.json"))) == 3
