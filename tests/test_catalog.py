import pandas as pd
import pytest

from catalog import validate_catalog


def sample():
    return pd.DataFrame([{
        "id": "pg-1", "title": "Example", "authors": "A Writer",
        "publication_year": None, "author_birth_years": "1800", "languages": "en",
        "subjects": "fiction", "source_url": "https://example.org/1",
        "metadata_source_url": "https://metadata.example.org/1",
        "source_name": "Example", "rights_status": "review required", "retrieved_at": "2026-12-17",
    }])


def test_unknown_publication_year_is_kept_unknown():
    assert pd.isna(validate_catalog(sample()).loc[0, "publication_year"])


def test_duplicate_ids_are_rejected():
    frame = pd.concat([sample(), sample()], ignore_index=True)
    with pytest.raises(ValueError, match="unique"):
        validate_catalog(frame)


def test_invalid_publication_year_is_rejected():
    frame = sample()
    frame.loc[0, "publication_year"] = 0
    with pytest.raises(ValueError, match="between"):
        validate_catalog(frame)


def test_non_numeric_publication_year_is_rejected():
    frame = sample()
    frame.loc[0, "publication_year"] = "circa 1800"
    with pytest.raises(ValueError, match="numeric or blank"):
        validate_catalog(frame)


def test_invalid_source_url_is_rejected():
    frame = sample()
    frame.loc[0, "source_url"] = "javascript:alert(1)"
    with pytest.raises(ValueError, match="HTTP"):
        validate_catalog(frame)


def test_blank_catalog_id_is_rejected():
    frame = sample()
    frame.loc[0, "id"] = "  "
    with pytest.raises(ValueError, match="unique"):
        validate_catalog(frame)


def test_empty_catalog_with_schema_is_valid():
    frame = pd.DataFrame(columns=[
        "id", "title", "authors", "publication_year", "author_birth_years", "languages",
        "subjects", "source_url", "metadata_source_url", "source_name", "rights_status", "retrieved_at",
    ])
    assert validate_catalog(frame).empty
