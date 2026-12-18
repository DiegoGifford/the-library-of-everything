"""Shared catalog schema and validation."""

import csv
from datetime import date
from io import StringIO
from urllib.parse import urlsplit

import pandas as pd

REQUIRED = ("id", "title", "authors", "publication_year", "author_birth_years", "languages", "subjects", "source_url", "metadata_source_url", "source_name", "rights_status", "retrieved_at")
REQUIRED_VALUES = ("id", "title", "authors", "languages", "source_url", "metadata_source_url", "source_name", "rights_status", "retrieved_at")


def parse_catalog_csv(text):
    reader = csv.reader(StringIO(text.removeprefix("\ufeff"), newline=""), strict=True)
    headers = next(reader, [])
    if not headers or any(not column.strip() for column in headers) or len(set(headers)) != len(headers):
        raise ValueError("Catalog must have a header with nonblank, unique column names")
    records = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(headers):
            raise ValueError(f"Catalog row ending at CSV line {reader.line_num} has the wrong number of fields")
        records.append(row)
    return pd.DataFrame(records, columns=headers)


def _web_url(value):
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        return False
    return (
        url.scheme in {"http", "https"} and bool(url.hostname)
        and url.username is None and url.password is None
        and (port is None or port > 0)
        and not any(char.isspace() or char == "\\" for char in value)
    )


def _iso_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def catalog_errors(frame):
    """Return structural and field errors for both the app and audit."""
    values = frame.astype("string").fillna("").apply(lambda column: column.str.strip())
    ids = values.get("id", pd.Series("", index=values.index, dtype=str))
    errors = [
        {"row": 1, "id": "", "field": field, "issue": "missing column"}
        for field in REQUIRED if field not in values
    ]

    def add(field, mask, reason):
        for row, (invalid, identifier) in enumerate(zip(mask.fillna(False), ids), start=2):
            if invalid:
                errors.append({"row": row, "id": identifier, "field": field, "issue": reason})

    for field in REQUIRED_VALUES:
        if field in values:
            add(field, values[field].eq(""), "missing")
    add("id", ids.ne("") & ids.duplicated(keep=False), "duplicate")
    for field in ("source_url", "metadata_source_url", "publication_year_source_url"):
        if field in values:
            add(field, values[field].ne("") & ~values[field].map(_web_url).astype(bool), "invalid HTTP(S) URL")
    if "retrieved_at" in values:
        dates = values["retrieved_at"]
        add("retrieved_at", dates.ne("") & ~dates.map(_iso_date).astype(bool), "invalid YYYY-MM-DD date")
    if "publication_year" in values:
        raw_years = values["publication_year"]
        years = pd.to_numeric(raw_years, errors="coerce")
        add("publication_year", raw_years.ne("") & years.isna(), "publication years must be numeric or blank")
        add("publication_year", years.notna() & ~years.between(1, 2100), "publication years must be between 1 and 2100")
        add("publication_year", years.between(1, 2100) & (years % 1 != 0), "publication years must be whole numbers")
    return errors


def validate_catalog(frame):
    errors = catalog_errors(frame)
    if errors:
        first = errors[0]
        field, issue = first["field"], first["issue"]
        if field == "id" and issue in {"missing", "duplicate"}:
            raise ValueError("Catalog IDs must be present and unique")
        raise ValueError(f"Catalog {field}: {issue} (row {first['row']})")
    years = pd.to_numeric(frame["publication_year"], errors="coerce")
    return frame.assign(publication_year=years)
