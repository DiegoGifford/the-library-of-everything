import json
import csv
from unittest.mock import patch

import pytest

from pipelines.collect_gutenberg import FIELDS, collect, main, normalize_book, replay_snapshot


def test_collect_normalizes_metadata_and_preserves_provenance():
    payload = {"results": [{
        "id": 42, "title": "A Book", "languages": ["en"],
        "authors": [{"name": "Writer, A", "birth_year": 1800}],
        "subjects": ["Fiction"],
    }], "next": None}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def __init__(self):
            self.data = json.dumps(payload).encode()

        def read(self):
            return self.data

    with patch("pipelines.collect_gutenberg.urlopen", return_value=Response()):
        rows = collect(1)

    assert rows[0]["id"] == "pg-42"
    assert rows[0]["publication_year"] == ""
    assert rows[0]["author_birth_years"] == "1800"
    assert rows[0]["metadata_source_url"] == "https://gutendex.com/books/42/"
    assert '"id": 42' in rows[0]["raw_metadata"]


def test_raw_metadata_survives_csv_round_trip(tmp_path):
    payload = {"id": 42, "title": "A, Book", "languages": ["en"], "authors": [], "subjects": ["A, B"]}

    class Response:
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def read(self): return json.dumps({"results": [payload], "next": None}).encode()

    with patch("pipelines.collect_gutenberg.urlopen", return_value=Response()):
        row = collect(1)[0]
    output = tmp_path / "catalog.csv"
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(row)
    with output.open(newline="", encoding="utf-8") as stream:
        loaded = next(csv.DictReader(stream))
    assert json.loads(loaded["raw_metadata"]) == payload


def test_collect_follows_pages_skips_non_english_and_respects_limit():
    pages = [
        {"results": [
            {"id": 1, "title": "French", "languages": ["fr"], "authors": [], "subjects": []},
            {"id": 2, "title": "First English", "languages": ["en"], "authors": [], "subjects": []},
        ], "next": "https://gutendex.com/books/?page=2"},
        {"results": [
            {"id": 3, "title": "Second English", "languages": ["en"], "authors": [], "subjects": []},
            {"id": 4, "title": "Third English", "languages": ["en"], "authors": [], "subjects": []},
        ], "next": None},
    ]

    class Response:
        def __init__(self, payload): self.payload = payload
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def read(self): return json.dumps(self.payload).encode()

    with patch("pipelines.collect_gutenberg.urlopen", side_effect=[Response(page) for page in pages]) as request, patch("pipelines.collect_gutenberg.time.sleep"):
        rows = collect(2)
    assert [row["id"] for row in rows] == ["pg-2", "pg-3"]
    assert request.call_count == 2
    assert request.call_args_list[1].args[0].full_url == pages[0]["next"]


def test_replay_preserves_source_values_without_a_network_request(tmp_path):
    book = {"id": 42, "title": "À Book", "languages": ["en"], "copyright": False}
    expected = normalize_book(book, "2025-01-01")
    snapshot = tmp_path / "source.csv"
    with snapshot.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(dict(expected, publication_year="1800", rights_status="Verify before reuse"))
    with patch("pipelines.collect_gutenberg.urlopen", side_effect=AssertionError("unexpected request")):
        assert replay_snapshot(snapshot) == [expected]
    assert expected["rights_status"].startswith("Unverified")
    assert expected["publication_year"] == ""
    assert json.loads(expected["raw_metadata"]) == book


def test_replay_rejects_a_mismatched_source_id(tmp_path):
    snapshot = tmp_path / "source.csv"
    with snapshot.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["id", "raw_metadata", "retrieved_at"])
        writer.writerow(["pg-99", json.dumps({"id": 42, "title": "Book", "languages": ["en"]}), "2025-01-01"])
    with pytest.raises(ValueError, match="source ID"):
        replay_snapshot(snapshot)


def test_collector_preserves_existing_output(tmp_path, monkeypatch):
    output = tmp_path / "catalog.csv"
    row = normalize_book({"id": 42, "title": "Book"}, "2025-01-01")
    monkeypatch.setattr("sys.argv", ["collect_gutenberg.py", "--output", str(output)])
    with patch("pipelines.collect_gutenberg.collect", return_value=[row]) as collect_rows:
        main()
        original = output.read_bytes()
        assert b"pg-42" in original
        with pytest.raises(SystemExit):
            main()
        collect_rows.assert_called_once()
    assert output.read_bytes() == original


def test_failed_csv_write_leaves_no_output(tmp_path, monkeypatch):
    output = tmp_path / "catalog.csv"
    monkeypatch.setattr("sys.argv", ["collect_gutenberg.py", "--output", str(output)])
    with patch("pipelines.collect_gutenberg.collect", return_value=[{"unexpected_field": "value"}]):
        with pytest.raises(SystemExit, match="Metadata collection failed"):
            main()
    assert list(tmp_path.iterdir()) == []
