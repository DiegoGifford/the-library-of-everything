"""Aggregate local MiniLM passage vectors into one centroid per corpus edition."""

import argparse
from hashlib import file_digest, sha256
from os import link
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pipelines.semantic_search import METHOD, MODEL_REVISION, load_passage_index, normalize


AGGREGATION = "mean-unit-passages-l2-v1"


def build_work_vectors(corpus_data, index_path, output):
    if output.exists():
        raise FileExistsError(f"output already exists: {output}")
    with index_path.open("rb") as source:
        passage_index_sha256 = file_digest(source, "sha256").hexdigest()
        source.seek(0)
        passages, vectors = load_passage_index(corpus_data, source)

    documents = {}
    rows = {}
    for i, (document, _) in enumerate(passages):
        identifier = document["id"]
        if documents.setdefault(identifier, document) is not document:
            raise ValueError(f"duplicate document ID: {identifier}")
        rows.setdefault(identifier, []).append(i)

    centroids = normalize(
        [vectors[indices].mean(axis=0, dtype=np.float64) for indices in rows.values()],
        len(rows),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        staged = Path(scratch) / "works.npz"
        np.savez_compressed(
            staged, vectors=centroids, document_ids=list(documents),
            titles=[document["title"] for document in documents.values()],
            passage_counts=[len(indices) for indices in rows.values()],
            aggregation=AGGREGATION, method=METHOD, revision=MODEL_REVISION,
            corpus_sha256=sha256(corpus_data).hexdigest(),
            passage_index_sha256=passage_index_sha256,
        )
        link(staged, output)
    return len(documents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("passage_index", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        count = build_work_vectors(args.corpus.read_bytes(), args.passage_index, args.output)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Work vector aggregation failed: {exc}") from exc
    print(f"Aggregated {count} work vectors in {args.output}")


if __name__ == "__main__":
    main()
