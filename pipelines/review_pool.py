"""Prepare a local relevance-review file from multiple evaluation reports."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from pipelines.search_texts import iter_passages


def reference_passage(documents, query_id, span):
    edition_id, start, end = span["edition_id"], span["start"], span["end"]
    document = documents.get(edition_id)
    if document is None or span["clean_sha256"] != document["clean_sha256"]:
        raise ValueError(f"query {query_id}: reference span does not match the cleaned edition {edition_id}")
    if type(start) is not int or type(end) is not int or not 0 <= start < end <= len(document["text"]):
        raise ValueError(f"query {query_id}: invalid reference offsets for {edition_id}")
    windows = (p for p in document["passages"] if p["start"] <= start and end <= p["end"])
    selected = min(windows, key=lambda p: (abs(p["start"] + p["end"] - start - end), p["start"]), default=None)
    if selected is None:
        raise ValueError(f"query {query_id}: no passage fully contains the reference span for {edition_id}")
    return selected["id"]


def make_pool(corpus_data, benchmark_data, reports):
    corpus_hash = sha256(corpus_data).hexdigest()
    benchmark_hash = sha256(benchmark_data).hexdigest()
    corpus = json.loads(corpus_data)
    documents = {document["id"]: document for document in corpus["documents"]}
    passages = {
        passage["id"]: {"id": passage["id"], "title": document["title"], "text": text}
        for document, passage, text in iter_passages(corpus)
    }
    benchmark = json.loads(benchmark_data)
    if "corpus_sha256" in benchmark and benchmark["corpus_sha256"] != corpus_hash:
        raise ValueError("judgments were created from a different corpus")
    source_queries = benchmark["queries"]
    candidates = {row["id"]: set(row["judgments"]) for row in source_queries}
    for row in source_queries:
        identifier = row["id"]
        candidates[identifier].update(
            reference_passage(documents, identifier, span) for span in row.get("reference_spans", [])
        )
    for report in reports:
        if report["corpus_sha256"] != corpus_hash or report["benchmark_sha256"] != benchmark_hash:
            raise ValueError("report was created from a different corpus or benchmark")
        retrieved = {row["id"]: row["retrieved_passage_ids"] for row in report["queries"]}
        if retrieved.keys() != candidates.keys():
            raise ValueError("report does not cover the benchmark queries")
        for identifier, passage_ids in retrieved.items():
            candidates[identifier].update(passage_ids)
    return {
        "corpus_sha256": corpus_hash,
        "queries": [
            {
                "id": row["id"], "query": row["query"], "judgments": row["judgments"],
                "candidates": [passages[pid] for pid in sorted(candidates[row["id"]])],
            }
            for row in source_queries
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("benchmark", type=Path)
    parser.add_argument("reports", type=Path, nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        pool = make_pool(
            args.corpus.read_bytes(), args.benchmark.read_bytes(),
            [json.loads(path.read_bytes()) for path in args.reports],
        )
        with args.output.open("x", encoding="utf-8") as output:
            json.dump(pool, output, ensure_ascii=False, indent=2)
            output.write("\n")
    except (KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Review pool failed: {exc}") from exc
    print(f"Wrote candidates for {len(pool['queries'])} queries to {args.output}")


if __name__ == "__main__":
    main()
