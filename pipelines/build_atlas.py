"""Project local edition vectors and measure how many neighbors the map preserves."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np

from pipelines.semantic_search import METHOD, MODEL_REVISION, normalize
from pipelines.work_vectors import AGGREGATION


CLASSICAL_PROJECTION = "classical-mds-unit-chord-v1"
PROJECTION = "metric-mds-squared-unit-chord-v1"
NEIGHBORS = 3
ATLAS_UMAP_SEED = 0


def nearest(distances, count):
    distances = distances.copy()
    np.fill_diagonal(distances, np.inf)
    return np.argsort(distances, axis=1, kind="stable")[:, :count]


def project(vectors):
    # For unit vectors, classical MDS on chord distances is the SVD of centered vectors.
    centered = vectors.astype(np.float64) - vectors.mean(axis=0, dtype=np.float64)
    left, singular, right = np.linalg.svd(centered, full_matrices=False)
    axes = right[:2]
    # Fix the arbitrary sign of each axis using its largest absolute loading.
    signs = np.sign(axes[np.arange(len(axes)), np.argmax(np.abs(axes), axis=1)])
    return left[:, :2] * singular[:2] * signs


def map_distances(points):
    return np.linalg.norm(points[:, None] - points[None, :], axis=2)


def refine_projection(points, targets):
    # Squared chord targets give distant pairs more separation while keeping their order.
    for _ in range(100):
        distances = map_distances(points)
        transform = np.divide(-targets, distances, out=np.zeros_like(distances), where=distances > 1e-12)
        np.fill_diagonal(transform, -transform.sum(axis=1))
        points = (transform @ points) / len(points)
    return points


def neighbor_overlap(original, mapped):
    return [len(set(a) & set(b)) for a, b in zip(original, mapped)]


def project_umap(vectors, seed):
    if len(vectors) < 4:
        raise ValueError("UMAP needs at least four editions")
    try:
        import umap
    except ImportError as exc:
        raise ValueError("install umap-learn in the comparison environment to use --umap") from exc

    settings = dict(
        n_neighbors=min(15, len(vectors) - 1), n_components=2,
        min_dist=0.1, metric="cosine", n_jobs=1,
    )
    points = umap.UMAP(random_state=seed, **settings).fit_transform(vectors)
    if points.shape != (len(vectors), 2) or not np.isfinite(points).all():
        raise ValueError("UMAP must produce one finite 2D point per edition")
    return points, {"version": umap.__version__, "settings": settings}


def projection_inputs(corpus_data, work_data):
    corpus_hash = sha256(corpus_data).hexdigest()
    corpus = json.loads(corpus_data)
    if corpus["schema_version"] != 1:
        raise ValueError("expected a version 1 corpus")
    documents = {doc["id"]: doc for doc in corpus["documents"]}
    if len(documents) != len(corpus["documents"]) or len(documents) < 3:
        raise ValueError("the atlas requires at least three distinct editions")
    with np.load(BytesIO(work_data), allow_pickle=False) as archive:
        if (
            archive["method"].item() != METHOD
            or archive["revision"].item() != MODEL_REVISION
            or archive["aggregation"].item() != AGGREGATION
        ):
            raise ValueError("unsupported work vector method or revision")
        if archive["corpus_sha256"].item() != corpus_hash:
            raise ValueError("work vectors were built for a different corpus")
        ids = archive["document_ids"].tolist()
        if len(ids) != len(documents) or set(ids) != documents.keys():
            raise ValueError("work vector edition IDs do not match the corpus")
        counts = archive["passage_counts"].tolist()
        if counts != [len(documents[identifier]["passages"]) for identifier in ids]:
            raise ValueError("work vector passage counts do not match the corpus")
        vectors = normalize(archive["vectors"], len(ids))

    order = sorted(range(len(ids)), key=ids.__getitem__)
    return documents, [ids[i] for i in order], vectors[order]


def build_atlas(corpus_data, work_data, *, include_umap=False):
    documents, ids, vectors = projection_inputs(corpus_data, work_data)
    cosine = np.clip(vectors @ vectors.T, -1, 1)
    k = min(NEIGHBORS, len(ids) - 2)
    original_neighbors = nearest(1 - cosine, k)
    classical = project(vectors)
    baseline = neighbor_overlap(original_neighbors, nearest(map_distances(classical), k))
    refined = refine_projection(classical, 2 * (1 - cosine))
    refined_overlap = neighbor_overlap(original_neighbors, nearest(map_distances(refined), k))
    projection, points, retained = CLASSICAL_PROJECTION, classical, baseline
    if sum(refined_overlap) > sum(baseline):
        projection, points, retained = PROJECTION, refined, refined_overlap

    atlas = {
        "schema_version": 1,
        "projection": projection,
        "embedding_method": METHOD,
        "model_revision": MODEL_REVISION,
        "corpus_sha256": sha256(corpus_data).hexdigest(),
        "work_vectors_sha256": sha256(work_data).hexdigest(),
        "neighbors_k": k,
        "neighbor_retention": sum(retained) / (len(ids) * k),
        "classical_neighbor_retention": sum(baseline) / (len(ids) * k),
        "editions": [
            {
                "id": identifier,
                "title": documents[identifier]["title"],
                "source": documents[identifier]["source"],
                "rights_basis": documents[identifier]["rights_basis"],
                "passage_count": len(documents[identifier]["passages"]),
                "x": float(points[i, 0]),
                "y": float(points[i, 1]),
                "neighbors_retained": retained[i],
                "neighbors": [
                    {"id": ids[j], "cosine": float(cosine[i, j])}
                    for j in original_neighbors[i]
                ],
            }
            for i, identifier in enumerate(ids)
        ],
    }
    if include_umap:
        umap_points, metadata = project_umap(vectors, ATLAS_UMAP_SEED)
        overlap = neighbor_overlap(original_neighbors, nearest(map_distances(umap_points), k))
        atlas["umap"] = {
            **metadata,
            "seed": ATLAS_UMAP_SEED,
            "points": {
                identifier: {
                    "x": float(umap_points[i, 0]),
                    "y": float(umap_points[i, 1]),
                    "neighbors_retained": overlap[i],
                }
                for i, identifier in enumerate(ids)
            },
        }
    return atlas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("work_vectors", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--umap", action="store_true", help="include a fixed-seed UMAP layout")
    args = parser.parse_args()
    try:
        atlas = build_atlas(args.corpus.read_bytes(), args.work_vectors.read_bytes(), include_umap=args.umap)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(atlas, output, ensure_ascii=False, indent=2, allow_nan=False)
            output.write("\n")
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Atlas build failed: {exc}") from exc
    print(f"Wrote {len(atlas['editions'])} atlas points to {args.output}")


if __name__ == "__main__":
    main()
