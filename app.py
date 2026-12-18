from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from catalog import validate_catalog


CATALOG = Path(__file__).parent / "data" / "sample" / "books.csv"


@st.cache_data
def load_catalog():
    return validate_catalog(pd.read_csv(CATALOG))


st.set_page_config(page_title="The Library of Everything", page_icon="📚", layout="wide")
st.title("The Library of Everything")
st.caption("Explore connections between books, ideas, and humanity.")
st.info("This starter atlas uses a small, curated sample. Positions and theme links are not model-generated yet.")

books = load_catalog()
if books.empty:
    st.warning("The catalog is empty. Add validated book records to data/sample/books.csv to explore the atlas.")
themes = sorted({theme.strip() for values in books["subjects"].dropna() for theme in values.split(";")})
with st.sidebar:
    selected_themes = st.multiselect("Themes", themes)
years = books["publication_year"].dropna().astype(int)
year_range = st.slider("Publication year", int(years.min()), int(years.max()), (int(years.min()), int(years.max()))) if not years.empty else None

visible = books if year_range is None else books[books["publication_year"].between(*year_range) | books["publication_year"].isna()]
if selected_themes:
    visible = visible[visible["subjects"].fillna("").apply(lambda value: any(t in value.split(";") for t in selected_themes))]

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
        selected = st.selectbox("Choose a work", visible["title"].tolist())
        book = visible.loc[visible["title"] == selected].iloc[0]
        st.markdown(f"### {book['title']}")
        year = str(int(book["publication_year"])) if pd.notna(book["publication_year"]) else "Publication year unknown"
        st.write(f"**{book['authors']}** · {year}")
        st.write("Subjects: " + str(book["subjects"]).replace(";", ","))
        st.write(f"Rights: {book['rights_status']}")
        st.link_button(f"View at {book['source_name']}", book["source_url"])
