# The Library of Everything: completion roadmap

This roadmap takes the current prototype to a browser-based literary discovery tool hosted on GitHub Pages, with reproducible offline data/ML pipelines in the repository. Work proceeds in order, with each phase producing a usable and reviewable result.

## Current baseline

- Streamlit catalog prototype with sample records and basic filters; target UI is static HTML/CSS/JavaScript on GitHub Pages.
- Small Gutenberg metadata collector; it does not fetch full text.
- Five hand-curated sample entries; the app chart is chronological, not semantic.
- No verified corpus, embeddings, model evaluations, automated checks, API, or deployment yet.

## Progress log

- **Phase 1, offline foundation:** normalized catalog fields and validation implemented; sample app aligned to `subjects` and `publication_year`; Gutenberg collector emits separate author birth years, leaves publication year unknown, and retains source URLs plus raw API JSON; catalog audit command and data dictionary added.
- Catalog fixture includes `metadata_source_url`; pytest suite passes (6 tests); Python compile checks pass.
- Offline corpus audit now reports record counts, uniqueness, field completeness, unknown publication dates, rights review counts, and optional row-level issue JSON. Sample audit: 5 records, 5 unique IDs, no blank required fields or flagged rights notes.
- Audit handles malformed schemas by reporting missing columns and row-level issues rather than crashing; a malformed one-row CSV produced 10 review findings. The sample audit produced zero issues.
- The collector retains the original API object as JSON. Its normalization and provenance are covered by a mocked API test.
- Raw collector metadata round-trips through CSV safely, including commas and nested JSON. Current automated suite: 8 passing tests; compilation checks pass.
- Live Gutenberg metadata check was attempted and blocked by DNS/network resolution (`nodename nor servname provided`). No live output was written or reviewed.
- **Offline Phase 1 app/setup milestone:** catalog validation accepts schema-correct empty catalogs; the app shows an empty-catalog prompt, retains undated records in the table/profile, and explains when the date chart is unavailable. README now documents these states and the local setup/check commands.
- Verified `pytest -q` (12 passed), Python compile checks, and the README audit command (5 records, 0 findings). Streamlit `AppTest` executed `app.py` with zero app exceptions. Starting the network server itself was blocked by sandbox socket permissions (`PermissionError`), so a browser/port launch was not verified.
- **Still open for Phase 1:** validate actual source records and rights notes through an accessible source; independently verify the curated sample’s metadata/rights; create Git history/project license/contribution notes and verify clean install/launch. This folder has no Git repository, and the live metadata check is blocked by DNS.

## Phases and completion gates

### 1. Repository foundation (1–3 days)

**Deliver:** Git repository and clean history; README setup validated; dependency lock or pinned environment; license and contribution guide; data rights/provenance policy; project issue list.

**Gate:** A new checkout installs and launches from documented commands. Keep datasets and secrets out of version control.

### 2. Trustworthy starter corpus (1–2 weeks)

**Deliver:** Correctly normalized work metadata schema; fixed publication-year sourcing (never infer publication year from author birth year); repeatable metadata ingest; reviewed initial English public-domain selection; source manifest with retrieval date, rights note, and stable identifiers; duplicate and missingness report.

**Gate:** Every included work has traceable metadata and a clear text/rights state. Reach 500 records only when the source and quality checks support it.

### 3. Text acquisition and reproducible processing (1–2 weeks)

**Deliver:** Opt-in text acquisition for approved sources, raw text outside Git, conservative cleaning, chapter/passage segmentation, stable passage IDs and offsets, text statistics, processing logs, data dictionary, and a small permitted fixture.

**Gate:** A clean rebuild produces the same processed records from documented inputs, and every passage traces to its source. Report failed and suspicious downloads instead of silently dropping them.

### 4. Transparent analysis baseline (1 week)

**Deliver:** Corpus exploration notebook/report; word and sentence counts, vocabulary, lexical diversity, sentence length, reading-time estimate and carefully caveated readability; TF-IDF baseline and initial query/relevance set.

**Gate:** Measures have documented definitions and are checked on small known examples. Explain corpus coverage limits.

### 5. Semantic engine and evaluation (2–4 weeks)

**Deliver:** Passage embeddings using a documented open model; reproducible aggregation to book vectors; cosine similarity; saved model/version metadata; lexical baseline comparison; human-reviewed query benchmark and Precision@K/nDCG results; failure analysis.

**Gate:** Recommendation quality is measured and limitations visible. No unlabelled vector is presented as literary truth.

### 6. Literary Atlas MVP (1–2 weeks)

**Deliver:** UMAP coordinates generated from saved vectors, interactive Plotly atlas, filters, title/concept lookup, neighboring books, profile panel, source and rights display, and explanation of map distance and model.

**Gate:** A visitor can find a work, inspect plausible neighbors, filter the corpus, and understand how points were produced. Validate neighborhood preservation and map stability.

### 7. Discovery and profiles (2–4 weeks)

**Deliver:** Natural-language and title search, recommendation by multiple books/ideas, book comparisons, useful profiles with text statistics/themes/provenance, author pages, and response evidence where rights allow.

**Gate:** Search and recommendation are evaluated against a broader intent set, with semantic relevance distinct from popularity.

### 8. Research features (4–8 weeks)

**Deliver:** Topic exploration; sentiment/emotion trajectories with validation; style and vocabulary comparisons; named entities where useful; author similarity; knowledge graph with algorithmic similarity clearly separated from documented influence; historical trend analyses with corpus caveats; reproducible notebooks and reports.

**Gate:** Each feature has a method note, evaluation or human review, and known limitations. Avoid publishing unsupported historical claims.

### 9. GitHub-hosted product hardening (2–4 weeks)

**Deliver:** Static frontend deployable by GitHub Pages; automated tests and CI; accessible interactions; performance and error handling; generated catalog/atlas JSON exports where licenses allow; no runtime server required for the public explorer. Add API/database only if later scale requires it.

**Gate:** GitHub Pages builds from the repository, core user journeys work in a browser, and data rights are enforced in published files.

### 10. Public release and ongoing expansion

**Deliver:** Public demo, polished README/screenshots, methodology and model cards, research reports, contribution workflow, release notes, monitoring and a prioritized expansion backlog. Later additions: multilingual literature, personal reading maps, 3D exploration, and larger corpora.

**Gate:** Public claims match measured capabilities; users can understand provenance, limitations, and how to contribute.

## Working cadence

For each phase: inspect the code and data it touches, implement the smallest complete slice, add a focused check for non-trivial logic, run the documented checks, update this roadmap with status and findings, then move to the next phase. Do not begin later stages on fabricated or unvalidated data. Revisit estimates as corpus size and model performance become known.

## Immediate next work

1. Retry a small live metadata collection when network access is available and review raw records, pagination, and rights notes.
2. Establish verified publication-year sourcing and review the sample records against source pages.
3. Add license/contribution docs and verify clean environment setup and app launch.
4. Add duplicate/missingness review outputs before scaling toward the 500-work target.
