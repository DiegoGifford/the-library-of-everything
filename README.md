# The Library of Everything

Explore hidden connections between books, ideas, and humanity.

A browser-based literary discovery tool designed to run as a static site from GitHub Pages, backed by a reproducible data-science repository. It grows toward an interactive semantic atlas.

## Status

The static catalog browses the sample editions. The static atlas can open a local file or load atlas metadata bundled with the site. The Streamlit app runs the local analysis and reader review workflows. The product target is a static atlas on GitHub Pages with release-reviewed data.

## Preview the static site

From the repository root, use Python's built-in HTTP server. The preview needs no Python packages or Node dependencies.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [the local preview](http://127.0.0.1:8000/) and stop the server with Control-C. Browse the illustrated **Shelf**, switch to **Table** for a compact view, or filter by title, author, subject, and publication year. Select a book to see its source links and provenance. If you double-click `index.html`, the page will show instructions for starting the server. You can also use the [GitHub Pages site](https://diegogifford.github.io/the-library-of-everything/).

The [static atlas preview](http://127.0.0.1:8000/atlas.html) opens atlas JSON from your machine, including `data/processed/atlas_scale_side_by_side.json` produced by the [40-edition build](#compare-projections-on-the-40-edition-cohort). Choose an edition from the list or the map, switch between available projections, and follow its full-vector neighbors. The selected file stays in the browser. Use Streamlit for the side-by-side comparison and reader review.

### Build and preview the static bundle

The builder creates a ZIP at a fresh path. With only `--output`, it bundles the sample catalog, static assets, and atlas page with its file picker. To preview the 40-edition atlas loading automatically, pass its export with `--atlas`.

```sh
site_preview=$(mktemp -d)
python3 -m pipelines.build_site --output "$site_preview/site.zip" --atlas data/processed/atlas_scale_side_by_side.json
python3 -m zipfile -e "$site_preview/site.zip" "$site_preview/the-library-of-everything"
python3 -m http.server 8010 --bind 127.0.0.1 --directory "$site_preview"
```

Open the [bundled preview](http://127.0.0.1:8010/the-library-of-everything/) and follow **Atlas**. The ZIP contains the site assets, code license, sample CSV, and the optional browser atlas metadata. The [release review](RELEASE_REVIEW.md) records the verified bundle and the scope of the license.

To reproduce the v1 candidate from a fresh checkout, use `--atlas data/release/atlas.json` in the same build command. That file is the reviewed browser export and includes both layouts for all 40 editions. The [manual Pages workflow](.github/workflows/pages.yml) checks its digest and uploads the extracted ZIP. See the [release handoff](RELEASE_REVIEW.md#github-pages-handoff) for the publishing steps.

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
python -m py_compile app.py atlas_view.py review_app.py catalog.py pipelines/collect_gutenberg.py pipelines/audit_catalog.py pipelines/process_texts.py pipelines/audit_corpus.py pipelines/search_texts.py pipelines/evaluate_search.py pipelines/fetch_pilot.py pipelines/semantic_search.py pipelines/review_pool.py pipelines/work_vectors.py pipelines/build_atlas.py pipelines/compare_atlas.py pipelines/build_site.py
node --check web/app.js
node --check web/atlas.js
node --test tests/web_app.test.js
python pipelines/audit_catalog.py data/sample/books.csv
```

The sample audit should report five records, zero validation errors, five unverified rights notes, and zero publication years without an evidence link. The dates refer to the works' first publication. The book profiles link to the date evidence and identify edition differences where known. Schema and value errors exit with status 1. Rights and possible duplicate findings are for review.

Streamlit's automated app checks cover an empty catalog, an undated catalog, and a subject filter that leaves only an undated work visible. The local HTTP preview was exercised in a browser with search, subject and year filters, and keyboard selection of a book profile.

## Rebuild and audit a saved metadata snapshot

The collector requires a fresh `--output` path for live collection and snapshot replay. It publishes the CSV after writing all rows.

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

The first command creates a new corpus file with cleaned text, hashes, word and vocabulary counts, and passage offsets. Choose a new output filename for each run. The second command ranks passages by the words they share with the query using TF-IDF and cosine similarity. It returns IDs and offsets into the local corpus. The public catalog serves metadata.

To read matching passages in the local Streamlit app, set `LOE_TEXT_CORPUS` to the processed file and bind the server to loopback:

```sh
LOE_TEXT_CORPUS=data/processed/local_corpus.json python -m streamlit run app.py --server.address 127.0.0.1
```

The local app reuses the passage search index while the corpus contents stay the same. Rebuilding the corpus refreshes the index on the next search.

### Check corpus coverage

```sh
python -m pipelines.audit_corpus data/processed/atlas_scale_corpus.json
```

The report verifies the cleaned text hashes, word and vocabulary counts, and passage IDs and offsets. It gives one row per edition with passage coverage, reading time at an assumed 200 words per minute, and literal front-matter signals from the first passage, including Gutenberg edition-selection text. Use the signals to find openings worth inspecting in the exact source. [40-edition review findings](data/pilot/README.md#passage-coverage-and-opening-material)

### Reproduce the three-book pilot

The pilot uses pinned files for *Alice’s Adventures in Wonderland*, *Pride and Prejudice*, and the 1818 edition of *Frankenstein*. The fetch command uses Project Gutenberg’s listed mirror for missing files and checks their hashes. It keeps verified files and reports a conflict if an existing or newly retrieved file differs. Raw and processed text stay in ignored directories. See the [pilot sources and results](data/pilot/README.md).

```sh
python -m pipelines.fetch_pilot
python -m pipelines.process_texts data/raw/pilot/text_manifest.json --output data/processed/pilot_corpus.json
python -m pipelines.evaluate_search data/processed/pilot_corpus.json data/pilot/judgments.json --k 5
```

For the [160-word experiment](data/pilot/README.md#160-word-pilot-experiment), give the corpus and index separate output paths. The processor defaults to 200 words, with a 40-word overlap for both sizes.

```sh
pilot_run=$(mktemp -d data/processed/pilot-160.XXXXXX)
python -m pipelines.process_texts data/raw/pilot/text_manifest.json --passage-words 160 --output "$pilot_run/corpus.json"
python -m pipelines.audit_corpus "$pilot_run/corpus.json"
python -m pipelines.semantic_search "$pilot_run/corpus.json" data/raw/minilm "$pilot_run/passages.npz"
```

Use the optional semantic environment for the last command. The original judgments refer to the 200-word corpus offsets. For a comparison across window sizes, the pilot report lists exact source spans to look for in ranked results.

### Compare semantic search and prepare a review

Install the optional runtime with `python -m pip install -r requirements-semantic.txt`. Save the pinned [ONNX model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/onnx/model.onnx) and [tokenizer](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/tokenizer.json) as `model.onnx` and `tokenizer.json` in `data/raw/minilm/`. The indexer checks both file hashes and runs inference locally.

```sh
python -m pipelines.semantic_search data/processed/pilot_corpus.json data/raw/minilm data/processed/pilot_minilm.npz
python -m pipelines.semantic_search data/processed/pilot_corpus.json data/raw/minilm data/processed/pilot_minilm.npz --query "white rabbit checks the time"
```

To compare the search methods and gather passages for review, use fresh output filenames:

```sh
python -m pipelines.evaluate_search data/processed/pilot_corpus.json data/pilot/judgments.json --k 5 > data/processed/lexical_review.json
python -m pipelines.evaluate_search data/processed/pilot_corpus.json data/pilot/judgments.json --k 5 --semantic-index data/processed/pilot_minilm.npz --model-dir data/raw/minilm > data/processed/semantic_review.json
python -m pipelines.review_pool data/processed/pilot_corpus.json data/pilot/judgments.json data/processed/lexical_review.json data/processed/semantic_review.json --output data/processed/pilot_review_pool.json
```

The pool includes existing labels and candidate excerpts for each query. Enter grades in the `judgments` dictionaries after reading candidates, then use the reviewed file in place of `data/pilot/judgments.json` for both evaluations. Keep the pool local because it contains passage text. See the [pilot comparison](data/pilot/README.md#semantic-comparison).

### Build work vectors for atlas development

After indexing the pilot passages, run the aggregation command with a new output filename:

```sh
python -m pipelines.work_vectors data/processed/pilot_corpus.json data/processed/pilot_minilm.npz data/processed/pilot_work_vectors.npz
```

The archive contains one 384-dimensional centroid per corpus edition, its passage count, and hashes of the corpus and passage index. The atlas builder uses this archive to compute a two-dimensional preview.

### Run the local 20-edition atlas

The expanded manifest preserves the three pilot editions and adds 17 source-checked editions. Fetching the texts uses the same checksum checks as the pilot. Install the optional semantic requirements and save the pinned MiniLM files as described above before indexing.

```sh
python -m pipelines.fetch_pilot --manifest data/pilot/atlas_manifest.json --output-dir data/raw/atlas
python -m pipelines.process_texts data/raw/atlas/text_manifest.json --output data/processed/atlas_corpus.json
python -m pipelines.semantic_search data/processed/atlas_corpus.json data/raw/minilm data/processed/atlas_passages.npz
python -m pipelines.work_vectors data/processed/atlas_corpus.json data/processed/atlas_passages.npz data/processed/atlas_works.npz
python -m pipelines.build_atlas data/processed/atlas_corpus.json data/processed/atlas_works.npz --output data/processed/atlas_preview_v2.json
LOE_ATLAS=data/processed/atlas_preview_v2.json python -m streamlit run app.py --server.address 127.0.0.1
```

If the corpus and work vectors already exist, start at the atlas build command. Choose a fresh output filename for a rebuild and use the same path in `LOE_ATLAS`. Click a point or choose an edition from the list. The profile ranks its nearest neighbors using the full vectors. On the 20-edition cohort, the refined 2D projection kept 35 of 60 top-three neighbor slots, up from 28 with classical scaling. See the [atlas comparison](data/pilot/README.md#expanded-atlas-cohort). Generated text, vectors, and coordinates stay in ignored directories.

To regenerate the expanded review pool, choose output paths that do not already exist:

```sh
python -m pipelines.evaluate_search data/processed/atlas_corpus.json data/pilot/judgments.json --k 5 > data/processed/atlas_lexical_review.json
python -m pipelines.evaluate_search data/processed/atlas_corpus.json data/pilot/judgments.json --k 5 --semantic-index data/processed/atlas_passages.npz --model-dir data/raw/minilm > data/processed/atlas_semantic_review.json
python -m pipelines.review_pool data/processed/atlas_corpus.json data/pilot/judgments.json data/processed/atlas_lexical_review.json data/processed/atlas_semantic_review.json --output data/processed/atlas_review_pool.json
```

### Compare projections on the 40-edition cohort

With the optional semantic environment active and the pinned MiniLM files in place, run the same pipeline against the [40-edition manifest](data/pilot/atlas_scale_manifest.json). Use fresh output filenames for rebuilds.

```sh
python -m pipelines.fetch_pilot --manifest data/pilot/atlas_scale_manifest.json --output-dir data/raw/atlas_scale
python -m pipelines.process_texts data/raw/atlas_scale/text_manifest.json --output data/processed/atlas_scale_corpus.json
python -m pipelines.semantic_search data/processed/atlas_scale_corpus.json data/raw/minilm data/processed/atlas_scale_passages.npz
python -m pipelines.work_vectors data/processed/atlas_scale_corpus.json data/processed/atlas_scale_passages.npz data/processed/atlas_scale_works.npz
python -m pipelines.build_atlas data/processed/atlas_scale_corpus.json data/processed/atlas_scale_works.npz --output data/processed/atlas_scale_preview.json
python -m pipelines.compare_atlas data/processed/atlas_scale_corpus.json data/processed/atlas_scale_works.npz
```

Once the 40-edition corpus and work vectors exist, use a separate Python 3.13 environment to build both layouts into one atlas file. The preview uses UMAP seed 0. The optional comparison report measures five seeds. See the [comparison results](data/pilot/README.md#projection-comparison-on-40-editions).

```sh
comparison_env=$(mktemp -d)
python -m venv "$comparison_env"
"$comparison_env/bin/python" -m pip install numpy==2.5.5 umap-learn==0.5.12
NUMBA_NUM_THREADS=1 "$comparison_env/bin/python" -m pipelines.build_atlas data/processed/atlas_scale_corpus.json data/processed/atlas_scale_works.npz --umap --output data/processed/atlas_scale_side_by_side.json
NUMBA_NUM_THREADS=1 "$comparison_env/bin/python" -m pipelines.compare_atlas data/processed/atlas_scale_corpus.json data/processed/atlas_scale_works.npz --umap
```

Launch the export from the regular Streamlit environment.

```sh
LOE_ATLAS=data/processed/atlas_scale_side_by_side.json python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
```

Open the [local atlas preview](http://127.0.0.1:8503/#local-literary-atlas). It starts in **MDS**, which preserved more local map neighbors as the corpus grew. Choose **UMAP** or **Side by side** to compare. Both maps share the title filter and edition selection. Click a point in either map or use **Atlas edition** to highlight the same work and see both retention counts. The two panels stack in a narrow window.

### Review the 40-edition atlas

1. Open the [local atlas](http://127.0.0.1:8503/#local-literary-atlas), choose **Side by side**, and find an edition you know.
2. Expand **Reader review** below the edition profile. Compare the books each map places closest to that edition. Use the full atlas to see how easy it is to move between books.
3. Record which map had more useful neighbors and which was easier to explore. Add an example or a note if helpful. Click **Save feedback locally** before selecting another edition. Leave either question blank if you only want to comment on one.

Each save writes a separate JSON file to `data/processed/atlas_reader_feedback/`. The app confirms the path. The files stay on your machine and Git ignores that folder.

Expand **Reader feedback summary** below the form to compare response counts for neighbor usefulness and ease of exploration. The summary covers all editions in the open atlas export. It counts skipped questions separately and lists written notes newest first with their edition titles. Saving refreshes the summary. Reload the atlas to see responses saved from another tab.

Click **Download feedback summary** to save `atlas_reader_feedback_summary.json` in your browser. It contains the same preference counts and groups written notes by edition ID and title.

To merge another reader's feedback, open **Reader feedback summary**, upload one or more of their individual JSON files from `data/processed/atlas_reader_feedback/`, and click **Import feedback**. Use files saved against the same atlas export. The app reports how many responses it added, found already saved, or rejected, and refreshes the summary. Renaming a file or reformatting its JSON still counts as one response.

### Grade passage candidates in the browser

Start the review app with a generated pool. This example opens the expanded atlas review pool. To review the original three-book pilot, use `data/processed/pilot_review_pool.json` instead. The app renders excerpts locally and exports a JSON file with query text, passage IDs, and the saved grades.

```sh
LOE_REVIEW_POOL=data/processed/atlas_review_pool.json python -m streamlit run review_app.py --server.address 127.0.0.1 --server.port 8502
```

Choose a query, expand a candidate, and assign a grade. Use **Download judgments** to keep your work between sessions. To resume, add `LOE_REVIEW_DRAFT=path/to/reviewed_judgments.json` before the same command. Pass the downloaded file to either evaluator once each query has at least one positive judgment.

Open **Progress by query** to see how many candidates are graded and how many remain for each prompt. **Next unfinished query** advances to the next prompt with candidates to grade. Use **Show ungraded candidates only** to focus on unfinished passages.

To combine grades from the same review pool in a running session, open **Merge saved judgments**, choose a downloaded JSON file, and click **Merge judgments**. Identical grades count once, and a disagreement leaves the current session intact. Resolve disagreements before merging the file again. Use **Download judgments** to save the merged result.

For the paired pilot review, build the 200-word and 160-word queues from the [shared queries and reference offsets](data/pilot/paired_review_queries.json). Use the optional semantic environment with the pinned MiniLM model. In the commands below, `pilot_run` is the [160-word build directory](#reproduce-the-three-book-pilot) containing `corpus.json` and `passages.npz`.

```sh
review_run=$(mktemp -d data/processed/pilot-paired.XXXXXX)
queries=data/pilot/paired_review_queries.json
for words in 200 160; do
    corpus=data/processed/pilot_corpus.json
    index=data/processed/pilot_minilm.npz
    if [ "$words" = 160 ]; then
        corpus="$pilot_run/corpus.json"
        index="$pilot_run/passages.npz"
    fi
    python -m pipelines.evaluate_search "$corpus" "$queries" --k 5 --retrieval-only > "$review_run/lexical-$words.json"
    python -m pipelines.evaluate_search "$corpus" "$queries" --k 5 --retrieval-only --semantic-index "$index" --model-dir data/raw/minilm > "$review_run/semantic-$words.json"
    python -m pipelines.review_pool "$corpus" "$queries" "$review_run/lexical-$words.json" "$review_run/semantic-$words.json" --output "$review_run/pilot-$words-pool.json"
done
```

Open each pool in a separate review app session by setting `LOE_REVIEW_POOL` to its filename and using a different server port. Both queues use the same six queries and start with blank grades. Newly generated pools and their downloaded judgments carry the SHA-256 of the exact corpus file. Earlier files continue to work through query and passage ID checks. Keep each download with its original corpus and MiniLM index.

Use `--k 5 --require-judged` when scoring the completed review for each window size and search method. Add the matching `--semantic-index` and `--model-dir` for MiniLM. Strict scoring requires an explicit grade for each retrieved result and at least one positive grade per query. Use grade `0` for a passage you have judged irrelevant. The [pilot report](data/pilot/README.md#160-word-pilot-experiment) describes how candidates were selected.

```sh
python -m pipelines.evaluate_search data/processed/pilot_corpus.json /path/to/reviewed_200.json --k 5 --require-judged
python -m pipelines.evaluate_search "$pilot_run/corpus.json" /path/to/reviewed_160.json --k 5 --require-judged
```

To review [six new queries for the added editions](data/pilot/atlas_queries.json), use the same corpus and local MiniLM index. Choose fresh output filenames. `--retrieval-only` produces ranked candidate IDs for the review pool without relevance scores.

```sh
python -m pipelines.evaluate_search data/processed/atlas_corpus.json data/pilot/atlas_queries.json --k 5 --retrieval-only > data/processed/atlas_draft_lexical.json
python -m pipelines.evaluate_search data/processed/atlas_corpus.json data/pilot/atlas_queries.json --k 5 --retrieval-only --semantic-index data/processed/atlas_passages.npz --model-dir data/raw/minilm > data/processed/atlas_draft_semantic.json
python -m pipelines.review_pool data/processed/atlas_corpus.json data/pilot/atlas_queries.json data/processed/atlas_draft_lexical.json data/processed/atlas_draft_semantic.json --output data/processed/atlas_draft_review_pool.json
LOE_REVIEW_POOL=data/processed/atlas_draft_review_pool.json python -m streamlit run review_app.py --server.address 127.0.0.1 --server.port 8502
```

If a query has no relevant candidate, retrieve a deeper pool with a larger `--k` before scoring it.

#### Review search on the 40-edition corpus

With the optional semantic environment active, combine the original six prompts with the six expansion prompts. Use the 40-edition corpus and its saved MiniLM index. Keep the generated queue local because it contains excerpts.

```sh
atlas_review=$(mktemp -d data/processed/atlas-scale-review.XXXXXX)
corpus=data/processed/atlas_scale_corpus.json
python - "$atlas_review/queries.json" <<'PY'
import json
import sys
from pathlib import Path

sources = ("data/pilot/paired_review_queries.json", "data/pilot/atlas_queries.json")
queries = [row for source in sources for row in json.loads(Path(source).read_bytes())["queries"]]
with Path(sys.argv[1]).open("x", encoding="utf-8") as output:
    json.dump({"queries": queries}, output, ensure_ascii=False, indent=2)
    output.write("\n")
PY
python -m pipelines.evaluate_search "$corpus" "$atlas_review/queries.json" --k 5 --retrieval-only > "$atlas_review/lexical.json"
python -m pipelines.evaluate_search "$corpus" "$atlas_review/queries.json" --k 5 --retrieval-only --semantic-index data/processed/atlas_scale_passages.npz --model-dir data/raw/minilm > "$atlas_review/semantic.json"
python -m pipelines.review_pool "$corpus" "$atlas_review/queries.json" "$atlas_review/lexical.json" "$atlas_review/semantic.json" --output "$atlas_review/pool.json"
```

Use the Python environment with Streamlit installed to start the reviewer. On the current 40 editions, the 12 prompts produce 108 ungraded candidates.

```sh
LOE_REVIEW_POOL="$atlas_review/pool.json" python -m streamlit run review_app.py --server.address 127.0.0.1 --server.port 8507
```

## Data policy

Keep source URLs, metadata-source URLs, retrieval dates, and a rights note with every catalog record. Leave the publication year blank when unknown and preserve author birth years separately. For sourced dates, record the evidence URL in `publication_year_source_url`. Rights review needs evidence for the exact edition, jurisdiction, and intended use before text can be redistributed. Keep generated files under the ignored data directories. See the [catalog data dictionary](DATA_DICTIONARY.md).

## License and credits

The [MIT License](LICENSE) covers the project code. The artwork, catalog data, and derived atlas data have separate rights considerations documented in the [release review](RELEASE_REVIEW.md). OpenAI ImageGen generated the reading-room and bookplate illustrations. The [artwork notes](web/assets/ARTWORK.md) record their provenance.
