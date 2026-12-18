# The Library of Everything
## Full build plan

**Project idea:** An interactive, data-driven atlas of literature and human ideas. Books are organized by their themes, meanings, style, and historical context, so readers can explore relationships that ordinary genre and popularity-based catalogs miss.

**Tagline:** Explore the hidden connections between books, ideas, and humanity.

This is a long-term flagship project. The public product will be a browser tool hosted as a static site on GitHub Pages. Data collection and model generation run offline or in GitHub Actions; the website consumes published, rights-cleared static data. Later features remain sequenced by their data and model dependencies.

---

## 1. Product vision and final scope

The finished Library of Everything will combine a public GitHub Pages literary discovery website, a reproducible data-science project, and a computational literary research laboratory.

### Reader-facing application

- **Literary Atlas:** Interactive 2D and, later, 3D maps of books positioned by semantic similarity. Users can zoom, pan, select books, filter by date, author, language, theme, and movement, and inspect data-driven clusters or literary “regions.”
- **Book Explorer:** A profile for each work with bibliographic metadata, themes, text statistics, reading time, readability, emotional progression, style measures, entities, related books, provenance, and rights status.
- **Discovery Engine:** Natural-language search and recommendations by themes, concepts, mood, writing style, favorite books, and passages. Support combinations of ideas, exclusions, and less-obvious alternatives.
- **Knowledge Graph:** Explore links among books, authors, themes, movements, places, and periods. Keep documented historical influence distinct from similarity inferred by algorithms.
- **Literary Time Machine:** Examine how themes, language, readability, and style vary across historical periods, with statistical context and caveats about corpus composition.
- **Comparison Laboratory:** Compare books or authors through themes, vocabulary, sentence structure, sentiment, readability, and semantic similarity; show shared and distinctive passages or vocabulary where licensing permits.
- **Author Explorer:** Bibliographies, recurring themes, style profiles, related authors, historical context, and changes over an author's career. An optional stylometry experiment can test author classification while checking for topic, translation, and period confounds.
- **Personal Literary Universe:** Optional reading-history import, personal map, reading trends, and recommendations that suggest unfamiliar areas of the corpus.
- **Research Laboratory:** Reproducible analysis notebooks, model evaluations, methodology, figures, and reports.
- **Developer access:** A documented API and data exports where source licenses allow.

### Data-science and engineering foundation

- A repeatable collection, cleaning, deduplication, analysis, and publishing pipeline.
- A structured catalog for books, editions, authors, passages, themes, sources, and model outputs.
- Baseline and advanced NLP models, semantic vectors, clustering, recommendations, sentiment and emotion analysis, named entities, stylometry, and network analysis.
- Evaluations, human review, provenance, model versioning, and documented limits.
- A maintainable repository, automated checks, deployment, documentation, and community contribution process.

### Guiding principles

1. Start with public-domain full texts and clearly record source and rights status.
2. Use metadata-only records for modern works unless the text is licensed or permission is available.
3. Label text-derived profiles separately from metadata-only profiles.
4. Treat map coordinates and clusters as aids to exploration, not objective definitions of literary meaning.
5. Keep research results reproducible and explain uncertainty, bias, translations, and model limitations.
6. Design the data and API so the first small corpus can grow without rebuilding the project.

---

## 2. Build sequence at a glance

| Stage | Outcome | Indicative duration |
|---|---|---:|
| 0. Scope and setup | Repository, product decisions, data and rights policy | 2–4 days |
| 1. Corpus and metadata | Curated first corpus and reproducible ingest | 1–2 weeks |
| 2. Text analysis baseline | Clean texts, descriptive features, research notebook | 1 week |
| 3. Semantic core | Embeddings, similarity, topic exploration, evaluation | 1–2 weeks |
| 4. First Literary Atlas | Working interactive map and book profiles | 1–2 weeks |
| 5. Discovery MVP | Search, recommendations, filters, comparison | 1–2 weeks |
| 6. Research and relationship features | Sentiment, authors, graph, historical analyses | 2–4 weeks |
| 7. Product foundation | API, database, polished frontend, deployment | 2–4 weeks |
| 8. Expansion | Larger corpus, personalization, multilingual work, community | Ongoing |

These are planning estimates, not deadlines. For a solo developer learning parts of the stack, allow extra time for debugging, corpus quality, and evaluation. Build the early application in Python with Streamlit; move to a separate React/Next.js frontend and FastAPI backend only when the working prototype shows what needs to scale.

---

## 3. Detailed phases

### Phase 0 — Define the first release and prepare the project

**Purpose:** Make choices that keep the project coherent and prevent premature web development.

**Steps**

1. Create the GitHub repository `the-library-of-everything` and establish the README, license, contribution notes, issue labels, and project board.
2. Write a one-page product brief: target users, core promise, first release, non-goals for that release, and the longer-term features in this plan.
3. Set initial corpus boundaries: English-language public-domain works, a manageable mix of fiction and nonfiction, and a target of about 500 works for the first meaningful map.
4. Choose stable identifiers and define how the system represents a work versus a particular edition or text file.
5. Decide on reproducibility and rights rules: store source URLs, retrieval date, license/rights status, attribution requirements, and allowed redistribution for each record.
6. Create an environment and dependency setup, code formatting rules, configuration conventions, and a small sample-data fixture.
7. Sketch the core user journeys: browse the atlas, search an idea, open a book profile, and compare two works.

**Deliverables**

- Repository skeleton and clear README describing the idea.
- Scope and data policy documents.
- Initial schema proposal and a small sample record.
- A milestone board ordered by dependency.

**Completion check**

A new contributor can understand the aim, install the project, see a sample record, and identify what the first release will demonstrate.

---

### Phase 1 — Build a trustworthy literary corpus

**Purpose:** Establish data quality and provenance before training or visualizing models.

**Steps**

1. Select source integrations: Project Gutenberg and Standard Ebooks for public-domain texts; Open Library and Wikidata for metadata and context; Google Books API only as supplemental metadata where its terms permit.
2. Create separate collectors for text and metadata. Each collector should be repeatable and should record retrieval details rather than silently overwriting earlier source values.
3. Build the initial catalog of roughly 500 selected works. Preserve source identifiers, alternate titles, author name variants, language, publication date or date range, text availability, and rights/provenance fields.
4. Normalize authors, dates, languages, titles, and editions. Keep the raw source values alongside normalized values so corrections can be audited.
5. Detect duplicate works and editions. Use identifiers first, then title-author matching and text fingerprints as supporting signals; flag uncertain cases for review instead of merging automatically.
6. Download and store raw texts outside the Git repository when size or licensing makes that appropriate. Commit only small permitted samples and scripts, not a large uncontrolled corpus.
7. Maintain a data dictionary and a source manifest. Document missing fields and known biases in time period, region, language, and genre.

**Deliverables**

- Repeatable metadata and text collection scripts.
- Raw-source manifest and normalized catalog.
- Deduplication review output.
- Data dictionary, rights notes, and corpus coverage report.

**Completion check**

The initial corpus can be rebuilt from documented sources, records have traceable provenance, duplicates are reviewed, and each work has a clear text-availability and rights state.

---

### Phase 2 — Clean, segment, and describe the texts

**Purpose:** Turn downloaded works into consistent, analyzable documents while preserving the source.

**Steps**

1. Retain an untouched raw text copy and produce a cleaned derivative. Remove known repository headers and footers, navigation, scanning artifacts, and obvious non-literary material without deleting meaningful authorial content.
2. Log cleaning actions and record when a text needs manual review. Keep cleaning conservative and reversible.
3. Segment each work into chapters and overlapping passages. Store stable passage IDs and offsets so search results can point back to the source text.
4. Calculate baseline statistics: word and sentence counts, vocabulary size, average sentence length, lexical diversity, dialogue share when detectable, and estimated reading time.
5. Add readability measures with a note that formulas may not transfer cleanly across historical language or genres.
6. Run exploratory analysis on coverage, missingness, date quality, text lengths, and outliers. Check that cleaning has not removed large portions of texts.
7. Create a notebook that explains the corpus and records the initial research questions.

**Deliverables**

- Versioned cleaning and segmentation pipeline.
- Passage index and text-statistics table.
- Data-quality report and exploratory notebook.
- A small, legally reusable sample for quick development.

**Completion check**

A user can trace every processed passage to its source and rerun the cleaning and statistics pipeline from documented inputs.

---

### Phase 3 — Establish the semantic and thematic engine

**Purpose:** Determine whether computational similarity supports useful literary exploration.

**Steps**

1. Build a simple lexical baseline with TF-IDF so semantic methods can be compared against a transparent reference.
2. Select an open-source Sentence Transformers model and embed passages rather than sending entire novels to models with limited context windows.
3. Create book-level vectors using documented aggregation choices, such as averaging passage vectors or weighting by passage length. Compare alternatives rather than assuming one is best.
4. Store vectors in a format suitable for the prototype; use FAISS locally first. Consider pgvector when a persistent service and API are justified.
5. Implement cosine-similarity retrieval for related books, passages, and authors.
6. Explore topic modeling with BERTopic and clustering with HDBSCAN. Use UMAP to create two-dimensional map coordinates; retain model and parameter versions with the results.
7. Inspect neighborhoods and clusters manually. Collect example queries and relevance judgments from a small human-reviewed benchmark.
8. Evaluate retrieval using Precision@K, Recall@K, and nDCG where relevance labels exist; assess topic coherence and interpretability; test map neighborhood preservation and cluster stability.
9. Record failure cases, including shared vocabulary without shared meaning, irony, translation effects, long-book aggregation, and corpus sampling bias.

**Deliverables**

- Reproducible embedding and vector-index pipeline.
- Lexical and semantic similarity baselines.
- Topic and cluster exploration notebook.
- Initial retrieval benchmark and model card.

**Completion check**

Given a title or text query, the system returns plausible neighbors with explainable evidence and documented evaluation. The team can identify where the model performs poorly.

---

### Phase 4 — Build the first Literary Atlas and book profiles

**Purpose:** Deliver the first visible expression of the project: a map that people can explore.

**Steps**

1. Create an initial Streamlit app with a two-dimensional Plotly map. Each point represents a book; its position comes from the saved UMAP output.
2. Add hover details and a selection panel with title, author, year, dominant themes, and source status.
3. Add filters for date range, author, theme/cluster, and text availability. Make clear that map distance is an approximation based on a particular model and corpus.
4. Let users search a title or concept and highlight matching points and nearest neighbors.
5. Build a book profile page with metadata, text statistics, themes, nearest books, provenance, and—when available—an emotional progression chart.
6. Add map color and shape encodings carefully, with a legend and accessible contrast.
7. Test the experience with a few sample exploration tasks and fix confusing interactions before expanding scope.

**Deliverables**

- Interactive 2D Literary Atlas.
- Searchable profiles for works in the first corpus.
- Data/model explanation and visible limitations.
- First deployable project demo.

**Completion check**

A visitor can open the app, search for a book or concept, explore nearby works, filter the map, and understand where the displayed data came from.

---

### Phase 5 — Complete the first discovery experience

**Purpose:** Make the atlas useful for finding books, not just viewing a visualization.

**Steps**

1. Add natural-language semantic search over book-level vectors; return matched books and short matched passages where text rights allow.
2. Add multi-book recommendations by combining several selected works or ideas. Explain recommendations with overlapping themes or relevant passages.
3. Add theme, concept, mood, and writing-style filters as the underlying features become reliable.
4. Support exclusions and “combine two ideas” searches. Test these against a manually written query set.
5. Implement book-to-book comparison: metadata, themes, vocabulary, sentence patterns, readability, sentiment trajectory, and semantic overlap.
6. Create an author explorer with bibliography, aggregate themes, similar authors, and historical context where metadata quality supports it.
7. Build an evaluation set from a range of user intents, not only famous books or obvious queries.
8. Keep popularity separate from semantic relevance and offer obscure alternatives when appropriate.

**Deliverables**

- Search and recommendation experience.
- Book comparison view.
- Initial author profiles.
- Retrieval evaluation report and documented tradeoffs.

**Completion check**

A user can describe a reading interest in ordinary language, get useful results, understand why results appeared, and compare works.

---

### Phase 6 — Add research features and literary relationships

**Purpose:** Expand the project from a discovery tool into a computational literary research laboratory.

**Feature tracks**

**A. Sentiment and emotion**

- Analyze passages or chapters, not just whole-book averages.
- Plot sentiment and emotion trajectories across normalized progress through the text.
- Compare model outputs with a manually annotated sample and discuss irony, narrator voice, and historical language.

**B. Knowledge graph**

- Define nodes for books, authors, themes, movements, periods, and places; define typed edges for authorship, membership, setting, shared themes, and inferred semantic similarity.
- Preserve evidence and provenance for each edge.
- Keep documented influence links separate from model-inferred relatedness.
- Visualize local neighborhoods first; add graph metrics such as centrality and bridge roles with careful interpretation.

**C. Literary history**

- Build analyses of themes, readability, vocabulary, style, and emotion over time.
- Use regression, confidence intervals, time-series methods, and sensitivity checks where justified.
- Control or stratify for genre, language, corpus size, and availability where possible; avoid claiming that the corpus represents all literature.

**D. Stylometry and author analysis**

- Build transparent style features and a logistic-regression baseline before more complex classifiers.
- Evaluate with author-level splits to reduce leakage, and test whether models learn topic, period, or translation instead of author style.
- Report macro F1, confusion matrices, and limits; frame anonymous-author identification as a research experiment, not a reliable attribution service.

**E. Independent research studies**

Develop notebooks and short reports that can stand alone, for example:

- Has the readability of the sampled corpus changed over time?
- Which themes have shifted across literary periods?
- How distinct are automatically discovered thematic clusters?
- Do novels exhibit recurring emotional trajectories?
- Which works connect otherwise separate semantic clusters?
- How do embedding approaches compare for literary retrieval?
- How representative is the corpus by era, geography, language, and form?
- How much do translation and genre affect measured style?

**Deliverables**

- Research notebooks, reports, figures, methodology, and evaluation outputs.
- Knowledge graph schema and explorer.
- Clearly bounded claims and sensitivity analyses.

**Completion check**

Each published analysis can be rerun, its data and method are described, and conclusions are calibrated to the corpus and evaluation evidence.

---

### Phase 7 — Turn the prototype into a maintainable platform

**Purpose:** Separate data services and user interface as usage and data volume grow.

**Steps**

1. Define a durable database schema for works, editions, authors, passages, sources, themes, entities, vectors, model runs, and graph edges.
2. Move from local files to PostgreSQL for application records; use DuckDB for reproducible analytical workflows where useful.
3. Build a FastAPI service for catalog search, profiles, recommendations, map data, and documented API access.
4. Build a polished React/Next.js frontend. Use Plotly or D3 for focused visualizations and Deck.gl only if map scale or performance calls for it.
5. Add a two-dimensional map first; evaluate whether a three-dimensional map helps exploration rather than adding it only for spectacle.
6. Add automated data validation, unit and integration checks, model/data versioning, logging, and CI with GitHub Actions.
7. Containerize reproducible services with Docker. Document local setup and deployment.
8. Deploy a public demo with sensible limits, privacy-conscious analytics, and cost monitoring.
9. Publish API and data documentation, including rate and rights restrictions.

**Deliverables**

- Database, API, and polished frontend.
- CI/CD and deployment workflow.
- User and developer documentation.
- Public demo and API reference.

**Completion check**

The application can be rebuilt and deployed from the repository, and frontend features use documented services rather than hidden notebook state.

---

### Phase 8 — Expand the literary universe

This is the ongoing roadmap after a strong public release.

- Grow from hundreds to thousands or tens of thousands of works as sourcing, storage, and evaluation permit.
- Add metadata-only modern books with clear labeling; analyze full texts only when legally permitted.
- Add multilingual corpora only with language-appropriate models and evaluation.
- Add a personal reading map through opt-in file import. Minimize retained user data and explain what is processed.
- Add optional reading-history connections to Goodreads or StoryGraph exports when formats and terms allow.
- Add 3D exploration, passage-level search, character relationship networks, geographic and historical views, and advanced style comparison when validated.
- Invite community corrections and contributions with review, provenance, and licensing rules.
- Maintain model and corpus versioning so users can distinguish changes caused by new data from changes caused by new methods.

---

## 4. Recommended repository layout

```text
the-library-of-everything/
├── README.md
├── LICENSE
├── CONTRIBUTING.md
├── pyproject.toml
├── docker-compose.yml
├── Makefile
├── data/
│   ├── raw/                 # ignored or externally stored as appropriate
│   ├── processed/
│   ├── metadata/
│   └── sample/
├── pipelines/
│   ├── collect_books.py
│   ├── collect_metadata.py
│   ├── clean_text.py
│   ├── deduplicate.py
│   └── build_database.py
├── src/
│   ├── embeddings/
│   ├── topics/
│   ├── sentiment/
│   ├── stylometry/
│   ├── recommendations/
│   ├── clustering/
│   ├── knowledge_graph/
│   └── evaluation/
├── notebooks/
├── research/
│   ├── reports/
│   ├── figures/
│   └── methodology/
├── models/                 # large model artifacts stored externally
├── database/
├── api/
├── frontend/               # introduced when the product warrants it
├── app/                    # initial Streamlit prototype
├── tests/
├── docs/
└── .github/workflows/
```

Do not commit large text corpora, embeddings, or model files directly when their size or licenses make that unsuitable. Provide scripts and manifests to recreate eligible artifacts.

---

## 5. Technology choices by maturity

| Need | First working version | Later platform option |
|---|---|---|
| Data work | Python, Pandas, NumPy | Polars where scale benefits |
| Statistical work | SciPy, Statsmodels, scikit-learn | Same, with reproducible pipelines |
| NLP | spaCy, Hugging Face | Language-specific model stack |
| Embeddings | Sentence Transformers | Versioned embedding service or batch pipeline |
| Topics and clustering | BERTopic, HDBSCAN, UMAP | Reproducible offline model jobs |
| Similarity index | FAISS | FAISS or pgvector, based on serving needs |
| Network analysis | NetworkX | Database-backed graph only if needed |
| Public UI | Static HTML/CSS/JavaScript, Plotly/D3 | GitHub Pages |
| Prototype UI | Streamlit for local exploration only | Static browser app consuming generated JSON |
| Data serving | Versioned JSON/CSV artifacts | GitHub Pages static files; no server required for MVP |
| Optional API/database | Not required for first release | Add FastAPI/PostgreSQL only if static delivery stops meeting needs |
| Research | Jupyter | Jupyter plus published reports |
| Reproducibility | pyproject, lockfile, Makefile | Docker, GitHub Actions, deployment pipeline |

Prefer the simplest option that supports a validated use case. Keep the analytical code reusable so the interface can change without discarding the data-science work.

---

## 6. Data model: what the system needs to remember

At minimum, model these entities:

- **Work:** conceptual literary work and stable project ID.
- **Edition/text source:** source identifier, edition details, retrieval date, file location, rights status, and text fingerprint.
- **Author:** names, aliases, dates, language, and sourced biographical context.
- **Passage:** work and edition links, chapter/order, offsets, and text availability.
- **Theme/topic:** label, origin (human, source metadata, or model), and confidence/evidence.
- **Feature set:** text statistics and readability values tied to a processing version.
- **Embedding/model run:** model name/version, parameters, vector location, and creation date.
- **Relationship:** typed connection, evidence, provenance, and whether documented or inferred.
- **Evaluation record:** query or comparison, judgment, method, and result.

This structure allows profiles to show where a claim came from and lets the project recalculate results after a new model or cleaning method.

---

## 7. Evaluation and quality bar

| Component | How to evaluate it |
|---|---|
| Catalog | Duplicate rate, missingness, source traceability, date and author review |
| Cleaning | Sampled before/after review, text retention, known boilerplate checks |
| Semantic search | Human relevance judgments, Precision@K, Recall@K, nDCG |
| Recommendations | Relevance, diversity, novelty, and user task feedback |
| Topic modeling | Coherence, stability, human interpretability |
| Clustering | Stability, qualitative review, and suitable quantitative measures |
| Literary map | Neighborhood preservation and map usability |
| Sentiment/emotion | Manually annotated passages and error analysis |
| Author classification | Author-level cross-validation, macro F1, confusion matrix, leakage checks |
| Historical analysis | Confidence intervals, sensitivity checks, corpus-composition controls |
| Pipeline | Repeated runs, schema checks, validation tests, version tracking |

A model score alone is not a quality guarantee. Keep examples of good and bad results, explain uncertainty, and invite human judgment where the task concerns interpretation.

---

## 8. First-release acceptance criteria

The first release is successful when it has all of the following:

1. A documented, legally reviewed corpus of approximately 500 public-domain works or a smaller corpus if source quality limits scale.
2. Repeatable collection, cleaning, deduplication, and descriptive-statistics steps.
3. Passage and book-level semantic vectors with a reproducible model version.
4. A searchable interactive 2D Literary Atlas with title, author, time, and theme filters.
5. Individual profiles with metadata, key text statistics, themes or clusters, similar works, and provenance.
6. A natural-language query that retrieves plausible works, with a small human-reviewed evaluation set.
7. A clear explanation of what map distance, similarity, and themes mean and what they do not mean.
8. A public README, setup instructions, methodology notes, and a working GitHub Pages deployment.

This first release is intentionally a real foundation for the full project, not a throwaway mockup. It should establish the catalog, pipeline, model evaluation, and reusable profiles that later features depend on.

---

## 9. Portfolio and research outputs

As the project matures, the repository should contain:

- A working public website and interactive literary map.
- A traceable literary database and automated pipeline.
- Search, recommendations, comparison, author profiles, and knowledge graph.
- Reproducible notebooks and independent research reports.
- Evaluation benchmarks, model cards, and methodology documentation.
- A documented developer API and carefully scoped data exports.
- A polished README with screenshots, architecture, demo link, setup, and future roadmap.
- A clear account of limitations, source rights, and corpus representation.

Together these demonstrate NLP, machine learning, applied statistics, data engineering, database design, network analysis, visualization, and software development in one connected project.

---

## 10. Start here: first two weeks

### Days 1–2

- Create the repository and project board.
- Write the product brief, first-release acceptance criteria, and rights/provenance policy.
- Choose a small representative starter set of works and one metadata source.

### Days 3–5

- Implement metadata ingestion and a source manifest.
- Download a small set of public-domain texts and preserve raw copies.
- Define work, edition, author, and source records.

### Days 6–8

- Clean and segment those texts.
- Calculate baseline text statistics.
- Review samples manually and document cleaning problems.

### Days 9–11

- Generate TF-IDF and Sentence Transformer vectors for passages.
- Compare nearest-neighbor results for a set of titles and concept queries.
- Record a first set of human relevance judgments.

### Days 12–14

- Generate UMAP coordinates and build the first Plotly/Streamlit map.
- Add selection details and basic filters.
- Write the first methods and limitations section in the README.

**First milestone:** A reproducible pipeline that turns a documented public-domain sample into an interactive semantic map with book details. Once this works, grow the corpus toward 500 and add the discovery features on top of the same foundation.

---

## 11. Cost and effort notes

The first data-science release can be built with Python and open-source models without paying for an AI API. Processing time and disk use will grow with the number of texts and passages. A custom domain, hosted database, or production deployment may add cost later; use free or low-cost services while the prototype is small and monitor usage before scaling.

The full vision is substantially larger than the initial 14-week build estimate. Treat the estimate as a path to a credible first platform, followed by ongoing expansion through senior year and beyond. The core success measure is a useful, evaluated literary discovery experience supported by data and methods that other people can inspect and reproduce.
