# Catalog data dictionary

One row represents a work-level catalog entry. The current sample is hand-curated; collector output is metadata from Gutendex and is not a verified literary corpus.

| Field | Meaning |
| --- | --- |
| `id` | Stable project key (`pg-<Gutenberg ID>` for Gutenberg records). |
| `title` | Work title as supplied by the source. |
| `authors` | Semicolon-separated source author names. |
| `publication_year` | Optional numeric publication year from a source; blank means unknown. Never substitute author birth year. |
| `author_birth_years` | Semicolon-separated author birth years where source provides them. |
| `languages` | Semicolon-separated language codes. |
| `subjects` | Semicolon-separated source subjects; not independently validated themes. |
| `source_url` | Public-facing source record. |
| `metadata_source_url` | API record used to collect metadata. |
| `raw_metadata` | Original API object serialized as JSON in collector output for auditability. Optional for curated app catalogs. |
| `source_name` | Human-readable source label. |
| `rights_status` | Rights review note; metadata collection does not establish text reuse rights. |
| `retrieved_at` | UTC retrieval date (`YYYY-MM-DD`). |

Full text is not collected by the metadata pipeline. Empty publication years and unresolved rights notes are expected and should be reported, not guessed away.
