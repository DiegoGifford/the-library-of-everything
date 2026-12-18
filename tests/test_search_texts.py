import json
from hashlib import sha256
import subprocess
import sys

from pipelines.process_texts import build_corpus
from pipelines.search_texts import rank_passages


def test_search_ranks_local_passages_and_reports_their_offsets(tmp_path):
    records = []
    # Original text written only to check ranking mechanics.
    for name, phrase in (
        ("river", "River river reeds."),
        ("town", "The town sits near a river."),
        ("music", "The violin and brass orchestra."),
    ):
        raw = phrase.encode()
        path = tmp_path / f"{name}.txt"
        path.write_bytes(raw)
        records.append({
            "id": name, "title": name, "path": path.name, "format": "plain",
            "source": "Original test text", "rights_basis": "Authored for this automated test",
            "raw_sha256": sha256(raw).hexdigest(),
        })
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"records": records}), encoding="utf-8")
    corpus = build_corpus(manifest)
    hits = rank_passages(corpus, "RIVER", 5)
    assert [hit["document_id"] for hit in hits] == ["river", "town"]
    assert 1 >= hits[0]["cosine"] > hits[1]["cosine"] > 0
    assert hits[0]["matched_terms"] == ["river"]
    first = corpus["documents"][0]
    assert hits[0]["passage_id"] == first["passages"][0]["id"]
    assert first["text"][hits[0]["start"]:hits[0]["end"]] == "River river reeds."
    assert rank_passages(corpus, "mountains", 5) == []

    path = tmp_path / "corpus.json"
    path.write_text(json.dumps(corpus), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "pipelines.search_texts", str(path), "river", "--limit", "1"],
        check=True, capture_output=True, text=True,
    )
    assert json.loads(result.stdout) == {"method": "tfidf-cosine-v1", "results": hits[:1]}
