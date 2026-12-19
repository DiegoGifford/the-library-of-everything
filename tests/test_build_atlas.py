from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import pytest

from pipelines.build_atlas import CLASSICAL_PROJECTION, PROJECTION, build_atlas
from pipelines.compare_atlas import compare_atlas
from pipelines.semantic_search import DIMENSIONS, METHOD, MODEL_REVISION
from pipelines.work_vectors import AGGREGATION


def atlas_inputs(ids, vectors):
    corpus = json.dumps({
        "schema_version": 1,
        "documents": [
            {"id": identifier, "title": identifier.title(), "source": "Local test source",
             "rights_basis": "Test fixture", "passages": [{"id": identifier}]}
            for identifier in ids
        ],
    }).encode()
    padded = np.zeros((len(ids), DIMENSIONS))
    padded[:, :vectors.shape[1]] = vectors
    archive = BytesIO()
    np.savez(
        archive, vectors=padded, document_ids=ids, passage_counts=[1] * len(ids),
        corpus_sha256=sha256(corpus).hexdigest(), method=METHOD,
        revision=MODEL_REVISION, aggregation=AGGREGATION,
    )
    return corpus, archive.getvalue()


@pytest.fixture
def inputs():
    return atlas_inputs(["right", "far", "close"], np.array([[1, 0], [-1, 0], [.8, .6]]))


def test_maps_real_distances_and_reports_neighborhood_overlap(inputs):
    atlas = build_atlas(*inputs)
    assert atlas == build_atlas(*inputs)
    assert atlas["projection"] == CLASSICAL_PROJECTION
    assert atlas["neighbors_k"] == 1
    assert atlas["neighbor_retention"] == 1
    assert atlas["classical_neighbor_retention"] == 1
    close, far, right = atlas["editions"]
    assert (close["id"], far["id"], right["id"]) == ("close", "far", "right")
    assert right["neighbors"] == [{"id": "close", "cosine": pytest.approx(.8)}]
    map_distance = np.hypot(right["x"] - close["x"], right["y"] - close["y"])
    assert map_distance == pytest.approx(np.sqrt(2 - 2 * .8))
    assert "text" not in close


def test_uses_refinement_when_it_keeps_more_neighbors():
    ids = list("abcdefgh")
    vectors = np.random.default_rng(17).normal(size=(len(ids), 4))
    inputs = atlas_inputs(ids, vectors)
    atlas = build_atlas(*inputs)
    assert atlas == build_atlas(*inputs)
    assert atlas["projection"] == PROJECTION
    assert atlas["classical_neighbor_retention"] == 21 / 24
    assert atlas["neighbor_retention"] == 1
    assert [row["neighbors_retained"] for row in atlas["editions"]] == [3] * len(ids)
    report = compare_atlas(*inputs)
    assert report["total_slots"]["3"] == 24
    assert report["retained_slots"][CLASSICAL_PROJECTION]["3"] == 21
    assert report["retained_slots"][PROJECTION]["3"] == 24


def test_rejects_vectors_for_a_different_corpus(inputs):
    corpus, vectors = inputs
    with pytest.raises(ValueError, match="different corpus"):
        build_atlas(corpus + b"\n", vectors)


def test_optional_umap_layout_uses_the_same_order_and_vector_neighbors(monkeypatch):
    inputs = atlas_inputs(
        ["z", "a", "m", "b"], np.array([[-1, 0], [1, 0], [0, -1], [0, 1]]),
    )
    coordinates = np.array([[4, 0], [0, 4], [0, -4], [-4, 0]])

    def fixed_layout(vectors, seed):
        assert seed == 0
        np.testing.assert_array_equal(vectors[:, :2], coordinates / 4)
        return coordinates, {"version": "fixture", "settings": {}}

    monkeypatch.setattr("pipelines.build_atlas.project_umap", fixed_layout)
    atlas = build_atlas(*inputs, include_umap=True)
    umap_layout = atlas.pop("umap")
    assert atlas == build_atlas(*inputs)
    assert umap_layout["seed"] == 0
    assert umap_layout["points"] == {
        key: {"x": x, "y": y, "neighbors_retained": 2}
        for key, (x, y) in zip("abmz", coordinates)
    }
