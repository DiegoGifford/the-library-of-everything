# The Library of Everything

Explore hidden connections between books, ideas, and humanity.

A browser-based literary discovery tool designed to run as a static site from GitHub Pages, backed by a reproducible data-science repository. It grows toward an interactive semantic atlas.

## Status

Early implementation. The Streamlit app is a local data prototype. The product target is a static browser app served by GitHub Pages; data and analysis are built offline and published as versioned static files. Semantic coordinates will only appear after a documented corpus and model exist.

## Preview the static site

From the repository root, use Python's built-in HTTP server. The preview needs no Python packages or Node dependencies.

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Open [the local preview](http://127.0.0.1:8000/) and stop the server with Control-C. The app loads `data/sample/books.csv` over HTTP. GitHub Pages serves the same static files.

## Set up the Python tools

Use Python 3.13 for the pinned check environment. From a fresh checkout, run these commands in the repository root. The sample catalog is included.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -c requirements-checks.txt pytest
```

Run `python -m streamlit run app.py` for the local analysis prototype. GitHub Actions uses the same Python setup and runs the JavaScript checks with Node 20. The Node checks use the built-in test runner.

Run the local checks and inspect the sample catalog with:

```sh
python -m pytest -q
python -m py_compile app.py catalog.py pipelines/collect_gutenberg.py pipelines/audit_catalog.py pipelines/process_texts.py pipelines/search_texts.py
node --check web/app.js
node --test tests/web_app.test.js
python pipelines/audit_catalog.py data/sample/books.csv
```

The sample audit should report five records, zero validation errors, five unverified rights notes, and zero publication years without an evidence link. The dates refer to the works' first publication. The book profiles link to the date evidence and identify edition differences where known. Schema and value errors exit with status 1. Rights and possible duplicate findings are for review.

Streamlit's automated app checks cover an empty catalog, an undated catalog, and a subject filter that leaves only an undated work visible. The local HTTP preview was exercised in a browser with search, subject and year filters, and keyboard selection of a book profile.

## Rebuild and audit a saved metadata snapshot

If you have a saved collector CSV with `raw_metadata`, keep an untouched copy under the ignored `data/raw/` directory. Replay reconstructs the normalized metadata from the saved API objects and keeps their recorded retrieval dates. It emits separate output with unknown publication years and unverified rights. Use a collector snapshot as input. Any later manual catalog edits belong in a separate file.

```sh
python pipelines/collect_gutenberg.py --from-snapshot data/raw/gutenberg_snapshot.csv --output data/processed/gutenberg_replay.csv
python pipelines/audit_catalog.py data/processed/gutenberg_replay.csv --issues data/processed/review.json --manifest data/processed/source_manifest.json
```

With only a clean checkout, you can run the same audit on `data/sample/books.csv`. Keep the CSV alongside its generated manifest to reproduce the audit. The manifest identifies the input by SHA-256 and records metadata provenance and text state for each entry.

## Process and search local text

Place the UTF-8 files you have permission to process under `data/raw/`, alongside a JSON manifest named `text_manifest.json`. Its `records` array contains one object per file. Supply these fields for each record:

| Field | Value |
| --- | --- |
| `id`, `title` | A stable document ID and display title. |
| `path` | A relative path within the manifest directory. |
| `format` | `plain` for ordinary text or `gutenberg` for text with Project Gutenberg start and end markers. |
| `source` | A source URL or a description that identifies the local copy. |
| `rights_basis` | The basis for processing this file. The pipeline records what you supply. |
| `raw_sha256` | SHA-256 of the original bytes, for example from `shasum -a 256 path/to/book.txt`. |

```sh
python -m pipelines.process_texts data/raw/text_manifest.json --output data/processed/local_corpus.json
python -m pipelines.search_texts data/processed/local_corpus.json "river reeds"
```

The first command creates a new corpus file with cleaned text, hashes, word and vocabulary counts, and passage offsets. Choose a new output filename for each run. The second command ranks passages by the words they share with the query using TF-IDF and cosine similarity. It returns IDs and offsets into the local corpus. The current sample catalog is metadata only. Automated tests use original text to exercise the pipeline and ranking.

## Data policy

Keep source URLs, metadata-source URLs, retrieval dates, and a rights note with every catalog record. Leave the publication year blank when unknown and preserve author birth years separately. For sourced dates, record the evidence URL in `publication_year_source_url`. Rights review needs evidence for the exact edition, jurisdiction, and intended use before text can be redistributed. Keep generated files under the ignored data directories. See the [catalog data dictionary](DATA_DICTIONARY.md).
