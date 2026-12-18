import json
import csv
from pathlib import Path
from unittest.mock import patch

from pipelines.collect_gutenberg import collect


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
    from pipelines.collect_gutenberg import FIELDS
    with output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerow(row)
    with output.open(newline="", encoding="utf-8") as stream:
        loaded = next(csv.DictReader(stream))
    assert json.loads(loaded["raw_metadata"]) == payload
