# Contributing

Thanks for helping improve The Library of Everything. Keep changes small and traceable to a source or reproducible method.

## Before submitting

- Open an issue for substantial feature work so scope and data needs are clear.
- Run the [local checks](README.md#set-up-the-python-tools) for code changes.
- For catalog changes, run `python pipelines/audit_catalog.py PATH_TO_CATALOG.csv --issues /tmp/catalog-issues.json` and include the audit summary.
- Do not add full book text, model artifacts, secrets, or unreviewed personal data.

## Catalog contributions

Include stable IDs, source and metadata-source URLs, retrieval date, and a rights note. Cite a publication year with `publication_year_source_url` when available. Leave unknown publication years blank. Keep raw source metadata and mark unresolved rights as `Unverified`.

## Pull requests

Explain the user-visible change, data provenance implications, and checks run. For UI changes, include a screenshot or a short manual verification note when possible. The project license has not yet been selected; do not assume that contribution means permission to redistribute third-party text.
