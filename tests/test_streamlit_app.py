import csv
from pathlib import Path
from shutil import copyfile

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def catalog(tmp_path):
    copyfile(ROOT / "app.py", tmp_path / "app.py")
    path = tmp_path / "data/sample/books.csv"
    path.parent.mkdir(parents=True)
    with (ROOT / "data/sample/books.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        books = list(reader)

    def render(rows):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        app = AppTest.from_file(str(tmp_path / "app.py")).run()
        assert not app.exception
        return app

    return books, render


def test_empty_catalog(catalog):
    _, render = catalog
    app = render([])
    assert any("The catalog is empty" in item.value for item in app.warning)
    assert not app.dataframe
    assert not app.selectbox
    assert not app.get("plotly_chart")


def test_undated_catalog(catalog):
    books, render = catalog
    app = render([dict(books[0], publication_year="")])
    assert app.dataframe[0].value["title"].tolist() == [books[0]["title"]]
    assert any("Publication year unknown" in item.value for item in app.markdown)
    assert not app.slider
    assert not app.get("plotly_chart")


def test_single_known_year_and_subject_filter(catalog):
    books, render = catalog
    app = render([books[0], dict(books[1], publication_year="")])
    assert not app.slider
    assert len(app.get("plotly_chart")) == 1
    app.multiselect[0].set_value(["imagination"]).run()
    assert not app.exception
    assert app.dataframe[0].value["title"].tolist() == [books[1]["title"]]
    assert not app.get("plotly_chart")


def test_same_title_records_keep_distinct_profiles(catalog):
    books, render = catalog
    app = render([books[0], dict(books[1], title=books[0]["title"])])
    chooser = app.selectbox[0]
    assert chooser.options == [
        "Pride and Prejudice · Jane Austen (pg-1342)",
        "Pride and Prejudice · Lewis Carroll (pg-11)",
    ]
    chooser.set_value("pg-11").run()
    assert not app.exception
    assert any("Lewis Carroll" in item.value and "1865" in item.value for item in app.markdown)
