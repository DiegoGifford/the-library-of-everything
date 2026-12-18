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

Passages use windows of up to 200 words with 40 words of overlap. A word is a run of Unicode letters that may include an internal apostrophe or hyphen. Vocabulary size counts case-folded words. Passage offsets are zero-based, end-exclusive Python string indices into the cleaned document. Passage IDs combine the document ID, cleaned text hash, and offsets.

The search command computes term frequencies and smoothed inverse passage frequencies over this local corpus. It ranks matches by cosine similarity, with ties ordered by document ID and offset. Queries with no vocabulary match return an empty list. Scores are lexical, depend on the supplied corpus, and have only been checked against test fixtures.
