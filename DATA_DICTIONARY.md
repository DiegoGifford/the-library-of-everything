# Catalog data dictionary

Each row represents one catalog record. For Gutenberg, its ID identifies an ebook record. Different ebook IDs can correspond to editions of the same work. The sample includes documented first-publication dates and curated subjects. The collector preserves metadata from Gutendex for source review.

| Field | Meaning |
| --- | --- |
| `id` | Stable project key (`pg-<Gutenberg ID>` for Gutenberg records). |
| `title` | Work title as supplied by the source. |
| `authors` | Semicolon-separated source author names. |
| `publication_year` | First publication year of the work, from 1 to 2100, or blank for unknown. Author birth years belong in their own field. |
| `publication_year_source_url` | Optional absolute HTTP(S) URL with evidence for the stated publication year. A supplied link still needs source review. |
| `source_note` | Optional information about the linked ebook, such as an edition difference or an additional work in the file. |
| `author_birth_years` | Semicolon-separated author birth years where source provides them. |
| `languages` | Semicolon-separated language codes. |
| `subjects` | Semicolon-separated source subjects; not independently validated themes. |
| `source_url` | Public-facing source record. |
| `metadata_source_url` | Link to the metadata record. In the hand-curated sample it is a lookup reference. |
| `raw_metadata` | Original API object serialized as JSON in collector output for auditability. Optional for curated app catalogs. |
| `source_name` | Human-readable source label. |
| `rights_status` | Rights review note. Collector and sample entries use `Unverified`. Source copyright flags are preserved as evidence candidates in raw metadata. |
| `retrieved_at` | Recorded UTC retrieval date for collected entries (`YYYY-MM-DD`). The sample's dates are fixture values. |

The schema requires headers for the core fields. Author birth years, subjects, and publication years can have blank values. An audit counts missing dates, dates without an evidence URL, and incomplete fields. Exact ID collisions are validation errors. Case and whitespace normalized title and author matches flag possible duplicates for review.

Use the `row` in the JSON findings as a record number, with the header counted as row 1. Parser errors refer to the physical CSV line. A header-only catalog reports `null` for field completeness because there are no values to measure.

The generated source manifest has a version, the SHA-256 of the input CSV bytes, and records identified by catalog ID. Each record includes the source links, recorded retrieval date, publication year and its source link when available, rights note, and `metadata_only` text state. The manifest records the input's claims and supports comparison between runs. Source and rights review must still establish the evidence and any conditions for text use.

## Local processed corpus

The JSON corpus records the manifest hash and the raw and cleaned text hashes. Cleaning normalizes line endings, trims boundary whitespace, and removes the material outside a single Gutenberg marker pair for `gutenberg` inputs. Material inside the markers, such as a table of contents or notes, is preserved. An invalid marker pair, mismatched checksum, or unreadable file stops the build before output.

Passages default to windows of up to 200 words with 40 words of overlap. An explicit `--passage-words` records an alternate maximum in `passage_words`. The audit reconstructs windows using that stored value. A word is a run of Unicode letters that may include an internal apostrophe or hyphen. Vocabulary size counts case-folded words. Passage offsets are zero-based, end-exclusive Python string indices into the cleaned document. Passage IDs combine the document ID, cleaned text hash, and offsets.

The corpus audit checks version 1 hashes, vocabulary counts and passage windows against the processed text. Its JSON report records the corpus hash, edition and passage totals, groups of edition IDs with identical cleaned text, and per-edition counts. Reading time divides word count by an assumed 200 words per minute, rounded to one decimal. First-passage signals look for literal contents headings, transcriber notes, digitization credits, and a Gutenberg edition-selection paragraph. A signal points to material for review.

The search command computes term frequencies and smoothed inverse passage frequencies over this local corpus. It ranks matches by cosine similarity, with ties ordered by document ID and offset. Queries with no vocabulary match return an empty list. Scores are lexical and depend on the supplied corpus.

The evaluation benchmark lists query IDs, query text, and dictionaries that map passage IDs to relevance grades from 0 through 3. New review pools and their downloaded judgments include the SHA-256 of the source corpus file. The evaluator checks that fingerprint when supplied and rejects passage IDs absent from the corpus. `--require-judged` requires an explicit grade for each passage returned at the cutoff. Output includes per-query rankings, precision, nDCG, judgment coverage at the requested cutoff, and hashes of both input files. See the [pilot report](data/pilot/README.md) for the benchmark’s scope and limitations.

A review query can include `reference_spans` with `edition_id`, `clean_sha256`, and end-exclusive `start` and `end` offsets. Pool generation checks the cleaned-edition fingerprint and adds the containing passage closest to the span's midpoint. Ties go to the earlier window. Grades come from the benchmark's judgments.

The semantic NPZ index holds normalized 384-component passage vectors in corpus order, the corresponding passage IDs, the corpus SHA-256, method, and model revision. MiniLM inputs are truncated at 256 tokenizer tokens. The stored offset still identifies the full passage. The loader checks the corpus hash and passage IDs before comparing a normalized query vector with the indexed passages.

The work-vector NPZ averages the normalized passage vectors for each edition ID and normalizes the resulting centroids. It records edition IDs, titles, passage counts, the aggregation method, model revision, and the SHA-256 hashes of both inputs. Segments receive equal weight, so overlapping text can contribute to multiple segments. Different editions remain distinct even when they share a title.

The local atlas JSON binds the projection to the corpus and work-vector hashes. It stores the model revision, two coordinates per edition, passage counts, source and rights notes, and the closest editions by full-vector cosine similarity. Neighbor retention is the fraction of full-vector neighbors still among the nearest points in two dimensions, averaged over editions. The preview uses three neighbors when the cohort has at least five editions.

The builder compares classical multidimensional scaling on unit-vector chord distances with a 100-step refinement that fits squared chord distances. It exports the refined coordinates when they retain more neighbors and keeps the classical map on a tie. `projection` identifies the selected method. `classical_neighbor_retention` records the baseline. Both scores describe geometric preservation within the selected corpus. [SMACOF method](https://www.jstatsoft.org/article/view/v031i03).

An export built with `--umap` also includes a top-level `umap` object with the package version, fit settings, seed, and a `points` dictionary keyed by the same edition IDs. Each entry holds `x`, `y`, and `neighbors_retained` for the UMAP layout. The view computes UMAP's overall retention from these counts. Both layouts use the atlas's shared `neighbors_k` and full-vector neighbor list.

The optional browser bundle writes `data/atlas.json` with edition IDs, titles, source and rights notes, passage counts, map coordinates, retention, full-vector neighbor IDs and similarity scores, and available model and input provenance. The optional UMAP layout keeps its seed and coordinates. The [bundle instructions](README.md#build-and-preview-the-static-bundle) describe local preview and release review.

An atlas reader review is one local JSON record per explicit save. It includes `schema_version`, `atlas_sha256` for the exact export bytes, `edition_id`, `edition_title`, `neighborhood_preference`, `exploration_preference`, `notes`, and the UTC `saved_at` timestamp. A skipped question is `null`. Reader preferences describe perceived usefulness and ease of exploration.

The summary counts saved submissions with the SHA-256 of the open atlas. Each question has a separate count for skipped answers. Notes appear newest first, with edition titles taken from the atlas. The app reports unreadable and invalid files it skipped.

The downloadable summary JSON includes `schema_version`, `atlas_sha256`, `response_count`, `skipped_file_count`, and `preference_counts` for both questions. `notes_by_edition` uses stable edition IDs as keys. Each entry contains the current title and written notes with their timestamps, newest first within the edition.

Import uses individual feedback records for the exact atlas SHA-256. The summary counts each combination of edition, UTC timestamp, preferences, and note text once. File names and JSON formatting have no effect on that comparison. Valid imported responses are saved in the same local feedback directory.

The review pool combines retrieved passages from reports that share the same corpus and benchmark hashes. Each query retains its existing judgments and lists distinct candidate excerpts in passage-ID order. Unlabeled candidates remain absent from the judgments dictionary until reviewed.

The review app downloads only the evaluator's query and judgment fields. An omitted passage is ungraded. An explicit zero grade means a reviewer marked it irrelevant. A saved draft must match the pool's query IDs, text, and candidate passage IDs.

Merging a draft adds grades to the current review session. Matching grades count once. If either file assigns a different grade to the same query–passage pair, the full merge is rejected and the current grades stay intact. Download the merged judgments to keep them between sessions.
