from hashlib import sha256
import json

import numpy as np
import pytest

from pipelines.semantic_search import DIMENSIONS, METHOD, MODEL_REVISION
from pipelines.work_vectors import AGGREGATION, build_work_vectors


@pytest.fixture
def corpus_and_index(tmp_path):
    corpus = {"schema_version": 1, "documents": [
        {
            "id": "first-edition", "title": "A work", "text": "abc",
            "passages": [{"id": "p1", "start": 0, "end": 1}, {"id": "p2", "start": 1, "end": 3}],
        },
        {
            "id": "second-edition", "title": "A work", "text": "def",
            "passages": [{"id": "p3", "start": 0, "end": 3}],
        },
    ]}
    corpus_data = json.dumps(corpus).encode()
    vectors = np.zeros((3, DIMENSIONS), dtype=np.float32)
    vectors[:, :2] = [[3, 0], [0, 4], [-2, 0]]
    path = tmp_path / "passages.npz"
    np.savez_compressed(
        path, vectors=vectors, passage_ids=["p1", "p2", "p3"],
        method=METHOD, revision=MODEL_REVISION, corpus_sha256=sha256(corpus_data).hexdigest(),
    )
    return corpus_data, path


def test_aggregates_unit_passages_by_edition_and_records_input_hashes(tmp_path, corpus_and_index):
    corpus_data, index_path = corpus_and_index
    output = tmp_path / "works.npz"
    assert build_work_vectors(corpus_data, index_path, output) == 2
    with np.load(output, allow_pickle=False) as index:
        assert index["document_ids"].tolist() == ["first-edition", "second-edition"]
        assert index["titles"].tolist() == ["A work", "A work"]
        assert index["passage_counts"].tolist() == [2, 1]
        np.testing.assert_allclose(index["vectors"][:, :2], [[2 ** -0.5, 2 ** -0.5], [-1, 0]])
        np.testing.assert_allclose(np.linalg.norm(index["vectors"], axis=1), 1)
        assert index["corpus_sha256"].item() == sha256(corpus_data).hexdigest()
        assert index["passage_index_sha256"].item() == sha256(index_path.read_bytes()).hexdigest()
        assert index["method"].item() == METHOD
        assert index["revision"].item() == MODEL_REVISION
        assert index["aggregation"].item() == AGGREGATION
    before = output.read_bytes()
    with pytest.raises(FileExistsError):
        build_work_vectors(corpus_data, index_path, output)
    assert output.read_bytes() == before


def test_rejects_a_stale_or_misaligned_index(tmp_path, corpus_and_index):
    corpus_data, index_path = corpus_and_index
    output = tmp_path / "works.npz"
    with pytest.raises(ValueError, match="different corpus"):
        build_work_vectors(corpus_data + b"\n", index_path, output)
    with np.load(index_path, allow_pickle=False) as index:
        alternate = dict(index)
    alternate["passage_ids"] = ["p2", "p1", "p3"]
    misaligned = tmp_path / "misaligned.npz"
    np.savez_compressed(misaligned, **alternate)
    with pytest.raises(ValueError, match="passage IDs do not match"):
        build_work_vectors(corpus_data, misaligned, output)
    assert not output.exists()
