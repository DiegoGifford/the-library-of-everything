"""Review retrieved passages locally and download evaluator-compatible judgments."""

import json
from hashlib import sha256
from os import getenv
from pathlib import Path

import streamlit as st


GRADES = {
    None: "Ungraded",
    0: "0 · Irrelevant",
    1: "1 · Related mention",
    2: "2 · Relevant context",
    3: "3 · Direct match",
}


def initial_grades(pool, draft=None):
    queries = pool["queries"]
    if not queries:
        raise ValueError("the review pool has no queries")
    if draft is not None and "corpus_sha256" in draft and draft["corpus_sha256"] != pool.get("corpus_sha256"):
        raise ValueError("saved judgments require a review pool for the same corpus")
    prompts = {row["id"]: row["query"] for row in queries}
    grade_rows = draft["queries"] if draft is not None else queries
    if {row["id"]: row["query"] for row in grade_rows} != prompts or len(grade_rows) != len(queries):
        raise ValueError("saved judgments do not match these queries")
    known = {row["id"]: {item["id"] for item in row["candidates"]} for row in queries}
    grades = {}
    for row in grade_rows:
        judgments = row["judgments"]
        if any(pid not in known[row["id"]] or type(grade) is not int or grade not in GRADES
               for pid, grade in judgments.items()):
            raise ValueError("judgments contain an unknown passage or an invalid grade")
        grades[row["id"]] = dict(judgments)
    return grades


def export_grades(pool, grades):
    draft = {
        "queries": [
            {"id": row["id"], "query": row["query"], "judgments": grades[row["id"]]}
            for row in pool["queries"]
        ],
    }
    if "corpus_sha256" in pool:
        draft["corpus_sha256"] = pool["corpus_sha256"]
    return json.dumps(draft, ensure_ascii=False, indent=2) + "\n"


def merge_draft(pool, current, draft):
    incoming = initial_grades(pool, draft)
    for query_id, judgments in incoming.items():
        for passage_id, grade in judgments.items():
            if passage_id in current[query_id] and current[query_id][passage_id] != grade:
                raise ValueError(f"conflicting grade for {query_id}, passage {passage_id}")
    return {query_id: grades | incoming[query_id] for query_id, grades in current.items()}


def grade_key(identity, query_id, passage_id):
    return f"grade:{identity}:{query_id}:{passage_id}"


def show_review():
    st.set_page_config(page_title="Passage review", layout="centered")
    st.title("Passage review")
    st.write("Read each candidate against the query. Grade the passage itself and leave uncertain cases ungraded.")
    try:
        pool_bytes = Path(getenv("LOE_REVIEW_POOL", "data/processed/pilot_review_pool.json")).read_bytes()
        draft_path = getenv("LOE_REVIEW_DRAFT")
        draft_bytes = Path(draft_path).read_bytes() if draft_path else b""
        identity = (sha256(pool_bytes).hexdigest(), sha256(draft_bytes).hexdigest())
        pool = json.loads(pool_bytes)
        if st.session_state.get("review_identity") != identity:
            st.session_state["review_grades"] = initial_grades(pool, json.loads(draft_bytes) if draft_bytes else None)
            st.session_state["review_identity"] = identity
    except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
        st.error(f"Could not open the review: {exc}")
        return

    queries = {row["id"]: row for row in pool["queries"]}
    grades = st.session_state["review_grades"]
    with st.expander("Merge saved judgments"):
        draft = st.file_uploader("Saved judgments JSON", type="json", key=f"draft:{identity}")
        if st.button("Merge judgments", disabled=draft is None):
            try:
                merged = merge_draft(pool, grades, json.loads(draft.getvalue()))
            except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as exc:
                st.error(f"Could not merge judgments: {exc}")
            else:
                added = sum(len(items) - len(grades[query_id]) for query_id, items in merged.items())
                grades = st.session_state["review_grades"] = merged
                for query_id, judgments in grades.items():
                    for passage_id, grade in judgments.items():
                        key = grade_key(identity, query_id, passage_id)
                        if key in st.session_state:
                            st.session_state[key] = grade
                st.success(f"Grades added · {added}")

    query_ids = list(queries)
    query_key = f"review_query:{identity}"
    selected = st.selectbox("Query", query_ids, format_func=lambda key: queries[key]["query"], key=query_key)
    active = queries[selected]
    counts = {key: len(row["candidates"]) for key, row in queries.items()}
    total = sum(counts.values())
    completed = sum(len(items) for items in grades.values())
    st.caption(f"{completed} of {total} candidates graded across {len(queries)} queries")
    with st.expander("Progress by query"):
        st.table([
            {"Query": row["query"], "Graded": len(grades[key]), "Remaining": counts[key] - len(grades[key])}
            for key, row in queries.items()
        ], hide_index=True)

    st.caption(f"{len(grades[selected])} of {counts[selected]} candidates graded for this query")
    active_index = query_ids.index(selected)
    next_query = next(
        (key for key in query_ids[active_index + 1:] + query_ids[:active_index] if len(grades[key]) < counts[key]),
        None,
    )

    def select_next():
        st.session_state[query_key] = next_query

    st.button("Next unfinished query", disabled=next_query is None, on_click=select_next)
    ungraded_only = st.checkbox("Show ungraded candidates only")
    if ungraded_only and len(grades[selected]) == counts[selected]:
        st.info("All candidates for this query are graded.")

    def save_grade(key, query_id, passage_id):
        grade = st.session_state[key]
        if grade is None:
            grades[query_id].pop(passage_id, None)
        else:
            grades[query_id][passage_id] = grade

    for number, item in enumerate(active["candidates"], 1):
        pid = item["id"]
        if ungraded_only and pid in grades[selected]:
            continue
        with st.expander(f"{number}. {item['title']}"):
            st.text(item["text"])
            key = grade_key(identity, selected, pid)
            if key not in st.session_state:
                st.session_state[key] = grades[selected].get(pid)
            st.selectbox(
                "Relevance", list(GRADES), format_func=GRADES.__getitem__, key=key,
                on_change=save_grade, args=(key, selected, pid),
            )

    if any(not any(items.values()) for items in grades.values()):
        st.info("Before evaluation, each query needs at least one positive grade. You can still download a draft.")
    st.download_button(
        "Download judgments", export_grades(pool, grades),
        file_name="reviewed_judgments.json", mime="application/json", on_click="ignore",
    )


if __name__ == "__main__":
    show_review()
