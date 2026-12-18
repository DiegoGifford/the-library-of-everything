# The Library of Everything

Explore hidden connections between books, ideas, and humanity.

A browser-based literary discovery tool designed to run as a static site from GitHub Pages, backed by a reproducible data-science repository. It grows toward an interactive semantic atlas.

## Status

Early implementation. The Streamlit app is a local data prototype. The product target is a static browser app served by GitHub Pages; data and analysis are built offline and published as versioned static files. Semantic coordinates will only appear after a documented corpus and model exist.

## Run locally

Requires Python 3.10 or newer. From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The GitHub Pages browser prototype can be previewed from the repository root with any static HTTP server, for example `python -m http.server 8000`, then open `http://localhost:8000`. GitHub Pages serves `index.html` directly from the repository once enabled in repository settings.

Run the local checks and inspect the sample catalog with:

```sh
pytest -q
python pipelines/audit_catalog.py data/sample/books.csv --issues /tmp/catalog-issues.json
```

An empty catalog shows a prompt to add validated records. Works without a publication year remain visible in the catalog and profile; the publication-year chart is omitted when no visible work has a known date. A chart with dates uses publication year only.

## Data policy

Keep source URLs, metadata-source URLs, retrieval dates, and a rights status with every work. Publication year may be blank when unknown; never substitute an author's birth year. The catalog validator accepts only HTTP(S) provenance links and numeric publication years in the range 1–2100. A “verify” or “review” rights note still requires human review before text reuse. Do not commit full texts unless their licenses permit redistribution. Generated data belongs in ignored `data/` directories.
