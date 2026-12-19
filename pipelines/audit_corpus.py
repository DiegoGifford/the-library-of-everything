"""Report local corpus coverage and flag opening material for review."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from pipelines.process_texts import OVERLAP_WORDS, WORD, passage_spans


# shortcut: literal opening markers flag obvious material; review the text before choosing any exclusions.
OPENING_SIGNALS = {
    "contents_heading": re.compile(r"^[ \t]*(?:table of )?contents[.:]?[ \t]*$", re.IGNORECASE | re.MULTILINE),
    "transcriber_note": re.compile(r"^[ \t]*\[?[ \t]*transcriber['’]s note\b", re.IGNORECASE | re.MULTILINE),
    "digitization_credit": re.compile(r"^[ \t]*\[?[ \t]*(?:produced|transcribed) by\b", re.IGNORECASE | re.MULTILINE),
    "edition_navigation": re.compile(
        r"^[ \t]*there are several editions of this ebook in the project gutenberg\s+collection\.",
        re.IGNORECASE | re.MULTILINE,
    ),
}
READING_WORDS_PER_MINUTE = 200


def audit_corpus(data):
    corpus = json.loads(data)
    if corpus["schema_version"] != 1 or corpus["overlap_words"] != OVERLAP_WORDS:
        raise ValueError(f"expected a version 1 corpus with a {OVERLAP_WORDS}-word overlap")
    passage_words = corpus["passage_words"]
    documents = corpus["documents"]
    if not isinstance(documents, list) or not documents:
        raise ValueError("expected at least one edition")

    editions = []
    seen = set()
    by_clean_hash = {}
    for document in documents:
        identifier = document["id"]
        if not isinstance(identifier, str) or not identifier.strip() or identifier in seen:
            raise ValueError("edition IDs must be nonblank and unique")
        seen.add(identifier)
        text = document["text"]
        digest = sha256(text.encode("utf-8")).hexdigest()
        if document["clean_sha256"] != digest:
            raise ValueError(f"{identifier}: cleaned text hash does not match")
        words = list(WORD.finditer(text))
        distinct = len({word[0].casefold() for word in words})
        if not words or document["word_count"] != len(words) or document["vocabulary_size"] != distinct:
            raise ValueError(f"{identifier}: word or vocabulary count does not match the text")
        expected = [
            (f"{identifier}:{digest}:{start}:{end}", start, end)
            for start, end in passage_spans(text, words, passage_words=passage_words)
        ]
        actual = [(row["id"], row["start"], row["end"]) for row in document["passages"]]
        if expected != actual or any(type(start) is not int or type(end) is not int for _, start, end in actual):
            raise ValueError(f"{identifier}: passage IDs or offsets do not cover the expected windows")

        opening = text[:expected[0][2]]
        by_clean_hash.setdefault(digest, []).append(identifier)
        editions.append({
            "id": identifier, "title": document["title"], "source": document["source"],
            "word_count": len(words), "vocabulary_size": distinct, "passage_count": len(actual),
            "reading_minutes_at_200_wpm": round(len(words) / READING_WORDS_PER_MINUTE, 1),
            "first_passage_signals": [label for label, pattern in OPENING_SIGNALS.items() if pattern.search(opening)],
        })
    return {
        "schema_version": 1, "corpus_sha256": sha256(data).hexdigest(),
        "edition_count": len(editions),
        "word_count": sum(row["word_count"] for row in editions),
        "passage_count": sum(row["passage_count"] for row in editions),
        "exact_text_duplicates": [ids for ids in by_clean_hash.values() if len(ids) > 1],
        "editions": editions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    args = parser.parse_args()
    try:
        report = audit_corpus(args.corpus.read_bytes())
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        raise SystemExit(f"Corpus audit failed: {exc}") from exc
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
