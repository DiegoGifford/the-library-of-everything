"""Shared catalog schema and validation."""

import pandas as pd
from urllib.parse import urlparse

REQUIRED = ("id", "title", "authors", "publication_year", "author_birth_years", "languages", "subjects", "source_url", "metadata_source_url", "source_name", "rights_status", "retrieved_at")


def validate_catalog(frame):
    missing = sorted(set(REQUIRED) - set(frame.columns))
    if missing:
        raise ValueError(f"Missing catalog columns: {', '.join(missing)}")
    if frame["id"].isna().any() or frame["id"].duplicated().any():
        raise ValueError("Catalog IDs must be present and unique")
    if frame["id"].astype(str).str.strip().eq("").any():
        raise ValueError("Catalog IDs must be present and unique")
    for field in ("title", "authors", "source_url", "metadata_source_url", "source_name", "rights_status"):
        if frame[field].isna().any() or frame[field].astype(str).str.strip().eq("").any():
            raise ValueError(f"Catalog field '{field}' must be present")
    years = pd.to_numeric(frame["publication_year"], errors="coerce")
    invalid_years = frame["publication_year"].notna() & frame["publication_year"].astype(str).str.strip().ne("") & years.isna()
    if invalid_years.any():
        raise ValueError("Publication years must be numeric or blank")
    if (years.dropna().lt(1) | years.dropna().gt(2100)).any():
        raise ValueError("Publication years must be between 1 and 2100")
    for field in ("source_url", "metadata_source_url"):
        valid = frame[field].astype(str).map(lambda value: urlparse(value).scheme in {"http", "https"} and bool(urlparse(value).netloc))
        if not valid.all():
            raise ValueError(f"Catalog field '{field}' must contain valid HTTP(S) URLs")
    return frame.assign(publication_year=years)
