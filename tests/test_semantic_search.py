import json

import numpy as np
import pytest

from pipelines.evaluate_search import evaluate
from pipelines.semantic_search import DIMENSIONS, METHOD, build_index, load_ranker


def test_semantic_index_preserves_passage_offsets_and_supports_evaluation(tmp_path):
    texts = ["A rabbit looks at a watch.", "A distant sail crossed the sea."]
    corpus = {"schema_version": 1, "documents": [
        {
            "id": f"doc{i}", "title": f"Fixture {i}", "text": text,
            "passages": [{"id": f"p{i}", "start": 2, "end": len(text)}],
        }
        for i, text in enumerate(texts)
    ]}
    corpus_data = json.dumps(corpus).encode()
    path = tmp_path / "index.npz"

    # Deterministic vectors exercise the index without downloading model weights in CI.
    def encode(batch):
        vectors = np.zeros((len(batch), DIMENSIONS))
        for i, text in enumerate(batch):
            vectors[i, int("sail" in text)] = 3
        return vectors

    assert build_index(corpus_data, path, encode) == 2
    rank = load_ranker(corpus_data, path, encode)
    first = rank("Checks the time", 1)[0]
    assert first["passage_id"] == "p0"
    assert first["start"] == 2 and first["end"] == len(texts[0])
    assert first["cosine"] == 1
    assert rank("  ", 2) == []
    benchmark = {"queries": [{"id": "time", "query": "Checks the time", "judgments": {"p0": 3}}]}
    result = evaluate(corpus, benchmark, 1, ranker=rank, method=METHOD)
    assert result["method"] == METHOD
    assert result["mean_ndcg_at_k"] == 1
    with pytest.raises(ValueError, match="different corpus"):
        load_ranker(corpus_data + b"\n", path, encode)
    with pytest.raises(FileExistsError):
        build_index(corpus_data, path, encode)
