"""Compare atlas projections on the same validated edition vectors."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from pipelines.build_atlas import (
    CLASSICAL_PROJECTION, NEIGHBORS, PROJECTION, map_distances, nearest,
    neighbor_overlap, project, project_umap, projection_inputs, refine_projection,
)


def compare_atlas(corpus_data, work_data, *, include_umap=False):
    documents, ids, vectors = projection_inputs(corpus_data, work_data)
    cosine_distances = 1 - np.clip(vectors @ vectors.T, -1, 1)
    cutoffs = sorted({1, min(NEIGHBORS, len(ids) - 2), min(5, len(ids) - 2)})
    original = {k: nearest(cosine_distances, k) for k in cutoffs}

    def retained_slots(points):
        if points.shape != (len(ids), 2) or not np.isfinite(points).all():
            raise ValueError("projection must produce one finite 2D point per edition")
        distances = map_distances(points)
        return {str(k): sum(neighbor_overlap(original[k], nearest(distances, k))) for k in cutoffs}

    classical = project(vectors)
    refined = refine_projection(classical, 2 * cosine_distances)
    result = {
        "corpus_sha256": sha256(corpus_data).hexdigest(),
        "work_vectors_sha256": sha256(work_data).hexdigest(),
        "editions": len(ids),
        "passages": sum(len(doc["passages"]) for doc in documents.values()),
        "numpy_version": np.__version__,
        "total_slots": {str(k): len(ids) * k for k in cutoffs},
        "retained_slots": {
            CLASSICAL_PROJECTION: retained_slots(classical),
            PROJECTION: retained_slots(refined),
        },
    }
    if include_umap:
        by_seed = {}
        for seed in range(5):
            points, metadata = project_umap(vectors, seed)
            by_seed[str(seed)] = retained_slots(points)
        result["umap"] = {**metadata, "retained_slots_by_seed": by_seed}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("work_vectors", type=Path)
    parser.add_argument("--umap", action="store_true", help="include the optional UMAP comparison")
    args = parser.parse_args()
    try:
        result = compare_atlas(args.corpus.read_bytes(), args.work_vectors.read_bytes(), include_umap=args.umap)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Atlas comparison failed: {exc}") from exc
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
