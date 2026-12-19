import json
from os import getenv
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from atlas_view import show_local_atlas
from catalog import parse_catalog_csv, validate_catalog
from pipelines.search_texts import build_search_index, rank_search_index


CATALOG = Path(__file__).parent / "data" / "sample" / "books.csv"


def load_catalog():
    return validate_catalog(parse_catalog_csv(CATALOG.read_text(encoding="utf-8")))


@st.cache_resource(max_entries=2)
def load_local_search(corpus_bytes):
    corpus = json.loads(corpus_bytes)
    if not isinstance(corpus, dict):
        raise ValueError("expected a processed corpus object")
    return build_search_index(corpus), {doc["id"]: doc for doc in corpus["documents"]}


def show_local_search(corpus_path):
    st.subheader("Search local passages")
    st.caption("Results use word overlap and TF-IDF ranking. Search the text corpus configured for this app.")
    with st.form("passage_search"):
        query = st.text_input("Words or phrase")
        submitted = st.form_submit_button("Find passages")
    if not submitted:
        return
    if not query.strip():
        st.info("Enter a word or phrase to start searching.")
        return
    try:
        index, documents = load_local_search(Path(corpus_path).read_bytes())
        results = rank_search_index(index, query, 5)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        st.error(f"Could not search the local corpus: {exc}")
        return
    if not results:
        st.info("No passages contain the search terms.")
        return
    for rank, result in enumerate(results, start=1):
        document = documents[result["document_id"]]
        start, end = result["start"], result["end"]
        with st.expander(f"{rank}. {result['title']}", expanded=rank == 1):
            st.caption(f"{result['document_id']} · Characters {start}–{end} · Matched words: {', '.join(result['matched_terms'])}")
            st.text(document["text"][start:end])


st.set_page_config(page_title="The Library of Everything", page_icon="📚", layout="wide")
st.title("The Library of Everything")
st.caption("Explore connections between books, ideas, and humanity.")
st.info("The sample catalog charts publication years. A local atlas can be loaded separately.")

books = load_catalog()
if books.empty:
    st.warning("The catalog is empty. Add validated book records to data/sample/books.csv to explore the atlas.")
subjects = books["subjects"].map(lambda value: [part.strip() for part in value.split(";") if part.strip()])
themes = sorted({theme for values in subjects for theme in values})
with st.sidebar:
    selected_themes = st.multiselect("Themes", themes)
    years = books["publication_year"].dropna().astype(int)
    year_range = None
    if years.nunique() > 1:
        first, last = int(years.min()), int(years.max())
        year_range = st.slider("Publication year", first, last, (first, last))

visible = books if year_range is None else books[books["publication_year"].between(*year_range) | books["publication_year"].isna()]
if selected_themes:
    visible = visible.loc[subjects.loc[visible.index].map(lambda values: any(t in values for t in selected_themes))]

left, right = st.columns([2, 1])
with left:
    st.subheader("Sample catalog")
    if visible.empty:
        st.write("No works match these filters.")
    else:
        st.dataframe(visible[["title", "authors", "publication_year", "subjects"]], hide_index=True, use_container_width=True)
    dated = visible.dropna(subset=["publication_year"])
    if not dated.empty:
        chart = px.scatter(dated, x="publication_year", y="authors", color="authors", hover_name="title", hover_data={"subjects": True}, title="Works by publication year")
        chart.update_layout(showlegend=False, xaxis_title="Publication year", yaxis_title="")
        st.plotly_chart(chart, use_container_width=True)
    elif not visible.empty:
        st.caption("Publication dates are unavailable for these works.")
with right:
    st.subheader("Book details")
    if visible.empty:
        st.write("No works match these filters.")
    else:
        by_id = visible.set_index("id")
        duplicate_titles = set(visible.loc[visible["title"].duplicated(keep=False), "title"])

        def work_label(identifier):
            item = by_id.loc[identifier]
            if item["title"] in duplicate_titles:
                return f"{item['title']} · {item['authors']} ({identifier})"
            return item["title"]

        selected = st.selectbox("Choose a work", by_id.index.tolist(), format_func=work_label)
        book = by_id.loc[selected]
        st.markdown(f"### {book['title']}")
        year = f"First published {int(book['publication_year'])}" if pd.notna(book["publication_year"]) else "Publication year unknown"
        st.write(f"**{book['authors']}** · {year}")
        if pd.notna(book["publication_year"]) and book.get("publication_year_source_url"):
            st.link_button("First publication evidence", book["publication_year_source_url"])
        st.write("Subjects: " + str(book["subjects"]).replace(";", ","))
        st.write(f"Rights: {book['rights_status']}")
        if book.get("source_note"):
            st.caption(book["source_note"])
        st.link_button(f"View at {book['source_name']}", book["source_url"])

if atlas_path := getenv("LOE_ATLAS"):
    show_local_atlas(atlas_path)

if corpus_path := getenv("LOE_TEXT_CORPUS"):
    show_local_search(corpus_path)
