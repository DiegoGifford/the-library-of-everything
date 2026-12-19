from hashlib import sha256
import json

import pytest

from pipelines.review_pool import make_pool


def test_review_pool_deduplicates_passages_and_keeps_unjudged_candidates_unlabeled():
    corpus = {"schema_version": 1, "documents": [{
        "id": "book", "title": "Book", "text": "one two",
        "passages": [
            {"id": "p1", "start": 0, "end": 3}, {"id": "p2", "start": 4, "end": 7},
        ],
    }]}
    benchmark = {"queries": [{"id": "q", "query": "words", "judgments": {"p1": 2}}]}
    corpus_data, benchmark_data = (json.dumps(data).encode() for data in (corpus, benchmark))
    report = {
        "corpus_sha256": sha256(corpus_data).hexdigest(),
        "benchmark_sha256": sha256(benchmark_data).hexdigest(),
        "queries": [{"id": "q", "retrieved_passage_ids": ["p2"]}],
    }
    pool = make_pool(corpus_data, benchmark_data, [report, report])
    assert pool["corpus_sha256"] == report["corpus_sha256"]
    row = pool["queries"][0]
    assert row["judgments"] == {"p1": 2}
    assert row["candidates"] == [
        {"id": "p1", "title": "Book", "text": "one"},
        {"id": "p2", "title": "Book", "text": "two"},
    ]
    with pytest.raises(ValueError, match="different corpus or benchmark"):
        make_pool(corpus_data, benchmark_data + b"\n", [report])
    with pytest.raises(ValueError, match="judgments were created from a different corpus"):
        make_pool(corpus_data + b"\n", json.dumps({**benchmark, "corpus_sha256": pool["corpus_sha256"]}).encode(), [])


def test_reference_spans_use_the_nearest_full_window_without_assigning_grades():
    text = "abcdefghijklmnop"
    digest = sha256(text.encode()).hexdigest()
    corpus = {"schema_version": 1, "documents": [{
        "id": "book", "title": "Book", "text": text, "clean_sha256": digest,
        "passages": [
            {"id": "later", "start": 4, "end": 12}, {"id": "earlier", "start": 2, "end": 10},
        ],
    }]}
    reference = {"edition_id": "book", "clean_sha256": digest, "start": 6, "end": 8}
    benchmark = {"queries": [{
        "id": "query", "query": "sample", "judgments": {}, "reference_spans": [reference, reference],
    }]}
    corpus_data = json.dumps(corpus).encode()

    row = make_pool(corpus_data, json.dumps(benchmark).encode(), [])["queries"][0]
    assert row["candidates"] == [{"id": "earlier", "title": "Book", "text": "cdefghij"}]
    assert row["judgments"] == {}

    reference.update(start=8, end=10)
    row = make_pool(corpus_data, json.dumps(benchmark).encode(), [])["queries"][0]
    assert row["candidates"][0]["id"] == "later"

    reference.update(start=9, end=14)
    with pytest.raises(ValueError, match="no passage fully contains the reference span"):
        make_pool(corpus_data, json.dumps(benchmark).encode(), [])

    reference["clean_sha256"] = "wrong-edition-digest"
    with pytest.raises(ValueError, match="does not match the cleaned edition"):
        make_pool(corpus_data, json.dumps(benchmark).encode(), [])
