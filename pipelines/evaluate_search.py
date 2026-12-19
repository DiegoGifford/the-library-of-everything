"""Retrieve review candidates or measure retrieval against relevance judgments."""

import argparse
from functools import partial
from hashlib import sha256
import json
from math import log2
from pathlib import Path
from statistics import mean

from pipelines.search_texts import build_search_index, rank_search_index


def discounted_gain(grades):
    return sum((2 ** grade - 1) / log2(rank + 1) for rank, grade in enumerate(grades, start=1))


def evaluate(corpus, benchmark, k, *, ranker=None, method="tfidf-cosine-v1", retrieval_only=False, require_judged=False):
    if k < 1:
        raise ValueError("k must be positive")
    if retrieval_only and require_judged:
        raise ValueError("requiring judgments is only supported when scoring")
    queries = benchmark["queries"]
    if not isinstance(queries, list) or not queries:
        raise ValueError("benchmark must contain a nonempty queries array")
    known_ids = {passage["id"] for doc in corpus["documents"] for passage in doc["passages"]}
    seen = set()
    rows = []
    for query in queries:
        identifier, terms, judgments = query["id"], query["query"], query["judgments"]
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            raise ValueError("query IDs must be nonblank and unique")
        seen.add(identifier)
        if not isinstance(terms, str) or not terms.strip():
            raise ValueError(f"query {identifier} is empty")
        if not isinstance(judgments, dict) or any(type(grade) is not int or not 0 <= grade <= 3 for grade in judgments.values()):
            raise ValueError(f"query {identifier} needs integer judgments from 0 through 3")
        if not retrieval_only and not any(judgments.values()):
            raise ValueError(f"query {identifier} needs at least one relevant passage")
        missing = judgments.keys() - known_ids
        if missing:
            raise ValueError(f"query {identifier} refers to unknown passages: {', '.join(sorted(missing))}")
        if ranker is None:
            ranker = partial(rank_search_index, build_search_index(corpus))
        hits = ranker(terms, k)
        retrieved = [hit["passage_id"] for hit in hits]
        if require_judged:
            unjudged = [passage for passage in retrieved if passage not in judgments]
            if unjudged:
                raise ValueError(f"query {identifier} has unjudged retrieved passages: {', '.join(unjudged)}")
        row = {
            "id": identifier,
            "query": terms,
            "retrieved_passage_ids": retrieved,
        }
        if not retrieval_only:
            grades = [judgments.get(passage, 0) for passage in retrieved]
            ideal = sorted(judgments.values(), reverse=True)[:k]
            row.update(
                precision_at_k=sum(grade > 0 for grade in grades) / k,
                ndcg_at_k=discounted_gain(grades) / discounted_gain(ideal),
                judged_at_k=sum(passage in judgments for passage in retrieved) / k,
            )
        rows.append(row)
    result = {"method": method, "k": k, "queries": rows}
    if not retrieval_only:
        result.update(
            mean_precision_at_k=mean(row["precision_at_k"] for row in rows),
            mean_ndcg_at_k=mean(row["ndcg_at_k"] for row in rows),
            mean_judged_at_k=mean(row["judged_at_k"] for row in rows),
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("benchmark", type=Path)
    parser.add_argument("--k", type=int, default=5)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--retrieval-only", action="store_true", help="retrieve candidates without computing scores")
    mode.add_argument("--require-judged", action="store_true", help="require an explicit grade for every retrieved passage")
    parser.add_argument("--semantic-index", type=Path)
    parser.add_argument("--model-dir", type=Path)
    args = parser.parse_args()
    if bool(args.semantic_index) != bool(args.model_dir):
        parser.error("--semantic-index and --model-dir must be provided together")
    try:
        corpus_data = args.corpus.read_bytes()
        benchmark_data = args.benchmark.read_bytes()
        corpus_hash = sha256(corpus_data).hexdigest()
        benchmark = json.loads(benchmark_data)
        if "corpus_sha256" in benchmark and benchmark["corpus_sha256"] != corpus_hash:
            raise ValueError("judgments were created from a different corpus")
        options = {}
        if args.semantic_index:
            from pipelines.semantic_search import METHOD, MiniLM, load_ranker

            model = MiniLM(args.model_dir)
            options = {
                "method": METHOD,
                "ranker": load_ranker(corpus_data, args.semantic_index, model.encode),
            }
        result = evaluate(
            json.loads(corpus_data), benchmark, args.k,
            retrieval_only=args.retrieval_only, require_judged=args.require_judged, **options,
        )
        result["corpus_sha256"] = corpus_hash
        result["benchmark_sha256"] = sha256(benchmark_data).hexdigest()
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Search evaluation failed: {exc}") from exc
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
