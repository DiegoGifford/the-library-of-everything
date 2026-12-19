"""Rank passages in a local processed corpus using TF-IDF and cosine similarity."""

import argparse
from collections import Counter
import json
from math import log, sqrt
from pathlib import Path

from pipelines.process_texts import WORD


def term_counts(text):
    return Counter(word[0].casefold() for word in WORD.finditer(text))


def iter_passages(corpus):
    if corpus.get("schema_version") != 1:
        raise ValueError("expected a version 1 corpus from process_texts")
    for document in corpus["documents"]:
        for passage in document["passages"]:
            start, end = passage["start"], passage["end"]
            if not 0 <= start < end <= len(document["text"]):
                raise ValueError(f"invalid passage offsets for {passage['id']}")
            yield document, passage, document["text"][start:end]


def build_search_index(corpus):
    passages = []
    frequency = Counter()
    for document, passage, text in iter_passages(corpus):
        counts = term_counts(text)
        frequency.update(counts.keys())
        passages.append((document, passage, counts))

    idf = {term: 1 + log((1 + len(passages)) / (1 + count)) for term, count in frequency.items()}
    return passages, idf


def rank_search_index(index, query, limit):
    if limit < 1:
        raise ValueError("limit must be positive")
    passages, idf = index
    query_vector = {term: count * idf[term] for term, count in term_counts(query).items() if term in idf}
    if not query_vector:
        return []
    query_norm = sqrt(sum(weight ** 2 for weight in query_vector.values()))
    results = []
    for document, passage, counts in passages:
        matched = sorted(query_vector.keys() & counts.keys())
        if not matched:
            continue
        dot = sum(query_vector[term] * counts[term] * idf[term] for term in matched)
        norm = sqrt(sum((count * idf[term]) ** 2 for term, count in counts.items()))
        results.append({
            "document_id": document["id"],
            "title": document["title"],
            "passage_id": passage["id"],
            "start": passage["start"],
            "end": passage["end"],
            "matched_terms": matched,
            "cosine": dot / (query_norm * norm),
        })
    results.sort(key=lambda hit: (-hit["cosine"], hit["document_id"], hit["start"]))
    return results[:limit]


def rank_passages(corpus, query, limit):
    if limit < 1:
        raise ValueError("limit must be positive")
    return rank_search_index(build_search_index(corpus), query, limit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("query")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    try:
        corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
        if not isinstance(corpus, dict):
            raise ValueError("corpus must be a JSON object")
        results = rank_passages(corpus, args.query, args.limit)
    except (KeyError, TypeError, ValueError, OSError) as exc:
        raise SystemExit(f"Passage search failed: {exc}") from exc
    print(json.dumps({"method": "tfidf-cosine-v1", "results": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
