"""Index and search local passages with a pinned MiniLM ONNX model."""

import argparse
from hashlib import file_digest, sha256
import json
from os import link
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from pipelines.search_texts import iter_passages


MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
MODEL_FILES = {
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}
METHOD = "all-MiniLM-L6-v2-onnx-mean-v1"
DIMENSIONS = 384
MAX_TOKENS = 256
BATCH_SIZE = 16


def normalize(vectors, count):
    vectors = np.asarray(vectors, dtype=np.float32)
    if vectors.shape != (count, DIMENSIONS) or not np.isfinite(vectors).all():
        raise ValueError("expected one finite 384-dimensional embedding per input")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms == 0):
        raise ValueError("embedding has an invalid norm")
    return vectors / norms


class MiniLM:
    def __init__(self, model_dir):
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise ValueError("install the optional dependencies from requirements-semantic.txt") from exc

        for name, expected in MODEL_FILES.items():
            with (model_dir / name).open("rb") as source:
                if file_digest(source, "sha256").hexdigest() != expected:
                    raise ValueError(f"{name} does not match the pinned model revision")
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=MAX_TOKENS)
        self.tokenizer.enable_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(
            str(model_dir / "model.onnx"), sess_options=options, providers=["CPUExecutionProvider"],
        )
        self.inputs = [item.name for item in self.session.get_inputs()]

    def encode(self, texts):
        embeddings = []
        for start in range(0, len(texts), BATCH_SIZE):
            batch = self.tokenizer.encode_batch(texts[start:start + BATCH_SIZE])
            values = {
                "input_ids": [item.ids for item in batch],
                "attention_mask": [item.attention_mask for item in batch],
                "token_type_ids": [item.type_ids for item in batch],
            }
            feed = {name: np.asarray(values[name], dtype=np.int64) for name in self.inputs}
            tokens = self.session.run(["last_hidden_state"], feed)[0]
            mask = np.asarray(values["attention_mask"], dtype=np.float32)[..., None]
            embeddings.append((tokens * mask).sum(axis=1) / mask.sum(axis=1))
        return np.concatenate(embeddings, axis=0)


def build_index(corpus_data, output, encode):
    passages = list(iter_passages(json.loads(corpus_data)))
    if not passages:
        raise ValueError("corpus has no passages to index")
    identifiers = [passage["id"] for _, passage, _ in passages]
    if len(set(identifiers)) != len(identifiers):
        raise ValueError("corpus contains duplicate passage IDs")
    if output.exists():
        raise FileExistsError(output)
    vectors = normalize(encode([text for _, _, text in passages]), len(passages))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as scratch:
        staged = Path(scratch) / "index.npz"
        np.savez_compressed(
            staged, vectors=vectors, passage_ids=identifiers, method=METHOD,
            revision=MODEL_REVISION, corpus_sha256=sha256(corpus_data).hexdigest(),
        )
        link(staged, output)
    return len(passages)


def load_passage_index(corpus_data, source):
    passages = [(document, passage) for document, passage, _ in iter_passages(json.loads(corpus_data))]
    identifiers = [passage["id"] for _, passage in passages]
    if not identifiers or len(set(identifiers)) != len(identifiers):
        raise ValueError("corpus must contain unique passage IDs")
    with np.load(source, allow_pickle=False) as index:
        if index["method"].item() != METHOD or index["revision"].item() != MODEL_REVISION:
            raise ValueError("semantic index uses an incompatible model")
        if index["corpus_sha256"].item() != sha256(corpus_data).hexdigest():
            raise ValueError("semantic index was built for a different corpus")
        if index["passage_ids"].tolist() != identifiers:
            raise ValueError("semantic index passage IDs do not match the corpus")
        vectors = normalize(index["vectors"], len(passages))
    return passages, vectors


def load_ranker(corpus_data, index_path, encode):
    passages, vectors = load_passage_index(corpus_data, index_path)

    def rank(query, limit):
        if limit < 1:
            raise ValueError("limit must be positive")
        if not query.strip():
            return []
        vector = normalize(encode([query]), 1)[0]
        scores = np.clip(vectors @ vector, -1, 1)
        return [
            {
                "document_id": passages[i][0]["id"], "title": passages[i][0]["title"],
                "passage_id": passages[i][1]["id"], "start": passages[i][1]["start"],
                "end": passages[i][1]["end"], "cosine": float(scores[i]),
            }
            for i in np.argsort(-scores, kind="stable")[:limit]
        ]

    return rank


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("model_dir", type=Path)
    parser.add_argument("index", type=Path)
    parser.add_argument("--query", help="search an existing index; omit to build a new index")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    try:
        corpus_data = args.corpus.read_bytes()
        model = MiniLM(args.model_dir)
        if args.query is None:
            count = build_index(corpus_data, args.index, model.encode)
            print(f"Indexed {count} passages in {args.index}")
        else:
            rank = load_ranker(corpus_data, args.index, model.encode)
            print(json.dumps({"method": METHOD, "results": rank(args.query, args.limit)}, indent=2))
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Semantic search failed: {exc}") from exc


if __name__ == "__main__":
    main()
