"""Build a local analysis corpus from UTF-8 text files listed in a manifest."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


PASSAGE_WORDS = 200
OVERLAP_WORDS = 40
WORD = re.compile(r"[^\W\d_]+(?:[’'-][^\W\d_]+)*")
GUTENBERG_MARKER = re.compile(
    r"^\*\*\* (START|END) OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\*\*\*[ \t]*$",
    re.MULTILINE | re.IGNORECASE,
)


def clean_text(raw, text_format):
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    if text_format == "gutenberg":
        markers = list(GUTENBERG_MARKER.finditer(text))
        if [marker[1].upper() for marker in markers] != ["START", "END"]:
            raise ValueError("expected one Project Gutenberg START marker followed by one END marker")
        text = text[markers[0].end():markers[1].start()]
    elif text_format != "plain":
        raise ValueError("format must be plain or gutenberg")
    text = text.strip()
    if "\0" in text or not WORD.search(text):
        raise ValueError("text must contain words and no NUL bytes")
    return text


def passage_spans(text, words, *, passage_words=PASSAGE_WORDS):
    if type(passage_words) is not int or passage_words <= OVERLAP_WORDS:
        raise ValueError(f"passage length must be an integer greater than the {OVERLAP_WORDS}-word overlap")
    step = passage_words - OVERLAP_WORDS
    for first in range(0, len(words), step):
        last = min(first + passage_words, len(words))
        # Include the punctuation and whitespace leading up to the next word.
        start = words[first].start() if first else 0
        end = words[last].start() if last < len(words) else len(text)
        yield start, end
        if last == len(words):
            break


def build_corpus(manifest_path, *, passage_words=PASSAGE_WORDS):
    manifest_data = manifest_path.read_bytes()
    manifest = json.loads(manifest_data)
    records = manifest.get("records") if isinstance(manifest, dict) else None
    if not isinstance(records, list) or not records:
        raise ValueError("manifest must contain a nonempty records list")

    root = manifest_path.resolve().parent
    documents = []
    seen = set()
    for row_number, record in enumerate(records, start=1):
        try:
            fields = ("id", "title", "path", "format", "source", "rights_basis")
            if not isinstance(record, dict) or any(
                not isinstance(record.get(field), str) or not record[field].strip()
                for field in fields
            ):
                raise ValueError("id, title, path, format, source and rights_basis are required strings")
            identifier = record["id"]
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", identifier) or identifier in seen:
                raise ValueError("id must be unique and contain only letters, digits, underscores or hyphens")
            relative_path = Path(record["path"])
            path = (root / relative_path).resolve()
            if relative_path.is_absolute() or not path.is_relative_to(root):
                raise ValueError("path must be relative to the manifest and stay within its directory")
            raw = path.read_bytes()
            digest = sha256(raw).hexdigest()
            if record.get("raw_sha256") != digest:
                raise ValueError("raw_sha256 does not match the input file")
            text = clean_text(raw, record["format"])
        except (ValueError, OSError) as exc:
            raise ValueError(f"Manifest record {row_number}: {exc}") from exc
        seen.add(identifier)
        clean_digest = sha256(text.encode("utf-8")).hexdigest()
        words = list(WORD.finditer(text))
        documents.append({
            **{field: record[field] for field in fields},
            "raw_sha256": digest,
            "clean_sha256": clean_digest,
            "text": text,
            "word_count": len(words),
            "vocabulary_size": len({word[0].casefold() for word in words}),
            "passages": [
                {"id": f"{identifier}:{clean_digest}:{start}:{end}", "start": start, "end": end}
                for start, end in passage_spans(text, words, passage_words=passage_words)
            ],
        })
    return {
        "schema_version": 1,
        "input_manifest_sha256": sha256(manifest_data).hexdigest(),
        "passage_words": passage_words,
        "overlap_words": OVERLAP_WORDS,
        "documents": documents,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--passage-words", type=int, default=PASSAGE_WORDS,
                        help=f"maximum words per passage (default: {PASSAGE_WORDS})")
    args = parser.parse_args()
    try:
        corpus = build_corpus(args.manifest, passage_words=args.passage_words)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(corpus, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Text processing failed: {exc}") from exc
    print(f"Wrote {len(corpus['documents'])} documents to {args.output}")


if __name__ == "__main__":
    main()
