import json
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import pytest

from pipelines.build_site import build_site


def test_site_contains_only_allowlisted_inputs_and_preserves_previous_build(tmp_path):
    output = tmp_path / "site.zip"
    build_site(output)
    with ZipFile(output) as site:
        assert set(site.namelist()) == {
            "LICENSE", "index.html", "atlas.html", "web/styles.css", "web/app.js", "web/atlas.js",
            "web/assets/reading-room.webp", "web/assets/bookplates.webp", "data/sample/books.csv",
        }
        assert b"MIT License" in site.read("LICENSE")
        assert b'href="LICENSE">MIT License</a>' in site.read("index.html")
        assert b"illustrations generated with OpenAI ImageGen" in site.read("index.html")
        assert b'data-atlas-url=""' in site.read("atlas.html")
    original = output.read_bytes()
    with pytest.raises(FileExistsError):
        build_site(output)
    assert output.read_bytes() == original
    repeat = tmp_path / "repeat.zip"
    build_site(repeat)
    assert repeat.read_bytes() == original


def test_optional_atlas_is_validated_and_only_browser_fields_are_included(tmp_path):
    point = {"x": 0, "y": 0, "neighbors_retained": 1, "text": "private point notes"}
    atlas = {
        "schema_version": 1, "projection": "classical-mds-unit-chord-v1", "neighbors_k": 1,
        "corpus_sha256": "example corpus fingerprint",
        "editions": [
            {
                **point, "id": identifier, "title": identifier, "passage_count": 1,
                "source": "https://example.org/book", "rights_basis": "Fixture",
                "neighbors": [{"id": neighbor, "cosine": 0.5, "text": "private neighbor note"}],
            }
            for identifier, neighbor in [("a", "b"), ("b", "a")]
        ],
        "umap": {"seed": 0, "points": {"a": point, "b": point}, "text": "private layout notes"},
        "feedback": {"text": "private feedback"},
    }
    source = tmp_path / "atlas.json"
    source.write_text(json.dumps(atlas))
    output = tmp_path / "site.zip"
    build_site(output, source)
    with ZipFile(output) as site:
        assert set(site.namelist()) == {
            "LICENSE", "index.html", "atlas.html", "web/styles.css", "web/app.js", "web/atlas.js",
            "web/assets/reading-room.webp", "web/assets/bookplates.webp", "data/sample/books.csv",
            "data/atlas.json",
        }
        assert b'data-atlas-url="data/atlas.json"' in site.read("atlas.html")
        raw = site.read("data/atlas.json")
        assert b"private" not in raw
        data = json.loads(raw)
        assert data["corpus_sha256"] == atlas["corpus_sha256"]
        assert data["neighbor_retention"] == 1
        assert data["editions"][0]["neighbors"] == [{"id": "b", "cosine": 0.5}]
        assert set(data["umap"]["points"]) == {"a", "b"}

    atlas["editions"][0]["neighbors"][0]["id"] = "missing"
    source.write_text(json.dumps(atlas))
    failed = tmp_path / "failed.zip"
    with pytest.raises(ValueError, match="neighbor list"):
        build_site(failed, source)
    assert not failed.exists()


def test_reviewed_release_atlas_builds_from_checkout(tmp_path):
    root = Path(__file__).resolve().parents[1]
    checksum, name = (root / "data/release/atlas.sha256").read_text().split()
    atlas = root / name
    raw = atlas.read_bytes()
    assert sha256(raw).hexdigest() == checksum
    output = tmp_path / "site.zip"
    build_site(output, atlas)
    with ZipFile(output) as site:
        assert site.read("data/atlas.json") == raw
    data = json.loads(raw)
    assert len(data["editions"]) == len(data["umap"]["points"]) == 40
