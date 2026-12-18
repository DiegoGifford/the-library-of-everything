# The Library of Everything: completion roadmap

This roadmap takes the current prototype to a browser-based literary discovery tool hosted on GitHub Pages, with reproducible offline data/ML pipelines in the repository. Work proceeds in order, with each phase producing a usable and reviewable result.

## Current baseline

- Static GitHub Pages catalog and a local Streamlit prototype. The user confirmed the initial Pages site loaded. The current working tree was verified using local previews.
- The five sample entries have independent evidence for first publication. The app chart uses those dates. Edition selection and rights review remain open.
- Gutenberg collection and replay handle metadata. A separate local pipeline can clean, count, segment, and search authorized text files.
- Automated Python and Node checks are available locally and configured in GitHub Actions. A reviewed literary text corpus, evaluated retrieval, semantic embeddings, and an API remain future work.

## Progress log

- **Phase 1, offline foundation:** normalized catalog fields and validation implemented; sample app aligned to `subjects` and `publication_year`; Gutenberg collector emits separate author birth years, leaves publication year unknown, and retains source URLs plus raw API JSON; catalog audit command and data dictionary added.
- Catalog fixture includes `metadata_source_url`; pytest suite passes (6 tests); Python compile checks pass.
- Offline corpus audit now reports record counts, uniqueness, field completeness, unknown publication dates, rights review counts, and optional row-level issue JSON. Sample audit: 5 records, 5 unique IDs, no blank required fields or flagged rights notes.
- Audit handles malformed schemas by reporting missing columns and row-level issues rather than crashing; a malformed one-row CSV produced 10 review findings. The sample audit produced zero issues.
- The collector retains the original API object as JSON. Its normalization and provenance are covered by a mocked API test.
- Raw collector metadata round-trips through CSV, including commas and nested JSON.
- An earlier collector attempt in this environment hit a DNS error. The user subsequently ran a successful five-record collection. This session reviewed and replayed the saved local CSV. A fresh live collector run and independent source review remain open.
- **Offline Phase 1 app/setup milestone:** catalog validation accepts schema-correct empty catalogs; the app shows an empty-catalog prompt, retains undated records in the table/profile, and explains when the date chart is unavailable. README now documents these states and the local setup/check commands.
- Verified `pytest -q` (12 passed), Python compile checks, and the README audit command (5 records, 0 findings). Streamlit `AppTest` executed `app.py` with zero app exceptions. Starting the network server itself was blocked by sandbox socket permissions (`PermissionError`), so a browser/port launch was not verified.
- **GitHub Pages discovery slice:** browser catalog supports title/author/subject search and year filtering; works are keyboard-activatable and open an accessible profile with metadata, rights note, and source link. Plan documents static Pages delivery. `node --check web/app.js` and Python tests pass; user reports the deployed page loads. Semantic recommendations and calculated map remain pending real model outputs.
- **Next browser milestone:** added a dedicated subject filter; book profiles now show author birth year, source label, rights note, and a protocol-checked source link. Verified with `node --check web/app.js` and `pytest -q` (12 passed). These edits are local and still need a browser review and push to appear on Pages.
- Added labels and a caption/header scopes to the browser search controls and catalog table. Rechecked JS syntax, all 12 Python tests, and `git diff --check`; all passed.
- Added a dependency-free Node interaction test for static catalog loading, subject filtering, profile selection, and empty search results; documented its command. Test and deployment to Pages remain separate: current edits are not pushed.
- Extended the browser test to cover keyboard profile selection, unknown publication dates, and year filtering; checks pass (`node --check`, Node test, 12 Python tests, `git diff --check`). Browser exercise still needs manual review, and the local changes are unpushed.
- Browser catalog now validates required CSV columns and row widths before rendering and reports a refresh/report action when loading or validation fails. Added malformed-schema interaction coverage. Verified two Node browser tests, 12 Python tests, JavaScript syntax, and diff whitespace.
- Corrected stale setup status: repository is initialized on `main`, has an `origin` remote, and the user reported initial push and GitHub Pages success. Current local changes remain uncommitted.
- Added `CONTRIBUTING.md` with code/data contribution checks and a structured bug report template; the template YAML parsed successfully.
- Added GitHub Actions checks for Python tests/audit/compilation and browser JS syntax/interaction tests. Local equivalents pass: 12 Python tests, 2 Node tests, syntax and compile checks, and sample audit (5 records, 0 findings). Workflow has not yet run on GitHub.
- Updated all five sample rights labels to `Unverified; jurisdiction and edition review required`; audit now correctly reports five review findings instead of implying clearance. Added a mocked two-page collector test for pagination, language filtering, and result limits. README commands now match CI's compile, Node, pytest, and audit checks, and explain the expected rights findings. Verified 13 Python tests, 2 Node tests, compile/syntax, audit (5 rights findings), and `git diff --check`.
- **Offline Phase 1 verified.** Installed the README dependencies in a fresh Python 3.13 environment, captured their versions, and reproduced the install in a second environment. `python -m pip check` found no broken requirements. Matching README and CI commands ran against a clean source copy without ignored data. Local checks passed with 23 Python tests, 2 Node interaction tests, Python compilation, and JavaScript syntax validation.
- **Local launch verified.** Both documented preview paths ran on loopback. The static browser check loaded the five sample books and exercised text search, subject and year filters, and keyboard profile selection. The Streamlit browser rendered the sample and book details. Streamlit AppTest covers empty, undated, and mixed catalogs, including the single known year and filtering down to an undated record.
- **Phase 2 groundwork verified.** The app and audit share CSV schema and value validation. The audit separates blocking errors from rights and duplicate review findings and reports publication years without source links. The sample audit found five such dates and five rights notes requiring review, with zero validation errors and zero duplicate candidates. The saved metadata snapshot had five blank years and five rights notes requiring review. Two offline replays produced identical CSVs and identical source manifests. The manifest includes the input hash, stable IDs, source links, recorded dates, rights notes, and metadata-only text status.
- **First-publication evidence added.** All five dates are linked to independent sources. The profiles show the year evidence and note relevant distinctions from the linked Gutenberg record. The local browser check confirmed both destinations and the additional-work note for Walden. The sample audit reports zero validation errors, zero missing year links, and five unresolved rights notes.
- **Live metadata check attempted.** A 40-record Gutendex run timed out while reading the response before writing a snapshot. The saved five-record snapshot remains available for offline replay.
- **Phase 3 local processing verified.** The pipeline checks input hashes, cleans UTF-8 text conservatively, and records raw and clean hashes and stable passage IDs with offsets. Tests from original fixture text verified byte-identical rebuilds, overlapping offsets, and rejection of incomplete or changed inputs. Corpus acquisition, edition-specific review, and chapter indexing remain future work.
- **Phase 4 lexical baseline verified.** Local passage search uses TF-IDF cosine similarity. Fixture tests checked ranking, exact offsets, result limits, and queries with no matching terms. No literary retrieval scores have been measured. Local checks passed with 31 Python tests, 2 Node tests, Python compilation, and JavaScript syntax checks.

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

1. Choose a project license. The contributor guide and pinned local setup are ready.
2. Run the configured checks on GitHub when the working changes are approved for publication.
3. Select exact editions for a first text pilot and document permission for the intended use. Resolve the bundled Walden ebook and choose which Frankenstein edition to analyze before building the local corpus.
4. With Gutendex access, collect and preserve a fresh metadata snapshot, then audit and review it before increasing the corpus size. See the replay and manifest commands in the [README](README.md#rebuild-and-audit-a-saved-metadata-snapshot).
5. Use the reviewed pilot corpus to check cleaning and passage coverage and write a small set of queries with passage relevance judgments. Measure the lexical baseline before testing semantic retrieval.
