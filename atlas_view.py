"""Interactive local atlas for the metadata and coordinates emitted by build_atlas."""

from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
from math import hypot, isfinite
from os import link
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import plotly.graph_objects as go
import streamlit as st

from catalog import _web_url


ATLAS_FEEDBACK_DIR = Path(__file__).resolve().parent / "data/processed/atlas_reader_feedback"
REVIEW_CHOICES = ("MDS", "UMAP", "About the same", "Neither", "Not sure")


def save_reader_feedback(feedback, *, response_key=None):
    ATLAS_FEEDBACK_DIR.mkdir(parents=True, exist_ok=True)
    destination = ATLAS_FEEDBACK_DIR / f"{response_key or uuid4().hex}.json"
    with TemporaryDirectory(dir=ATLAS_FEEDBACK_DIR) as temporary:
        staged = Path(temporary) / destination.name
        staged.write_text(json.dumps(feedback, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        link(staged, destination)
    return destination


def read_reader_feedback(raw, atlas_sha256, editions):
    record = json.loads(raw)
    if not isinstance(record["atlas_sha256"], str):
        raise ValueError("expected an atlas hash")
    if record["atlas_sha256"] != atlas_sha256:
        return None
    if "edition_id" not in record:
        raise ValueError("expected an individual saved feedback record")
    edition_id = record["edition_id"]
    neighborhood = record["neighborhood_preference"]
    exploration = record["exploration_preference"]
    notes = record["notes"]
    saved_at = datetime.fromisoformat(record["saved_at"])
    options = (*REVIEW_CHOICES, None)
    if (
        type(record["schema_version"]) is not int
        or record["schema_version"] != 1
        or edition_id not in editions
        or neighborhood not in options
        or exploration not in options
        or not isinstance(notes, str)
        or saved_at.utcoffset() is None
        or (neighborhood is None and exploration is None and not notes.strip())
    ):
        raise ValueError("invalid feedback record")
    saved_at = saved_at.astimezone(timezone.utc)
    normalized = {
        "schema_version": 1,
        "atlas_sha256": atlas_sha256,
        "edition_id": edition_id,
        "edition_title": editions[edition_id]["title"],
        "neighborhood_preference": neighborhood,
        "exploration_preference": exploration,
        "notes": notes,
        "saved_at": saved_at.isoformat(),
    }
    response_key = sha256(json.dumps(normalized, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    return response_key, (saved_at, normalized)


def import_reader_feedback(responses, atlas_sha256, editions):
    with st.form("atlas_feedback_import"):
        uploads = st.file_uploader(
            "Saved feedback files", type="json", accept_multiple_files=True,
            help="Choose individual JSON files from a reader’s atlas feedback folder.",
        )
        submitted = st.form_submit_button("Import feedback")
    if not submitted:
        return
    if not uploads:
        st.info("Choose at least one saved feedback file to import.")
        return

    added = duplicates = rejected = 0
    for upload in uploads:
        try:
            feedback = read_reader_feedback(upload.getvalue(), atlas_sha256, editions)
            if feedback is None:
                raise ValueError("feedback belongs to a different atlas export")
            response_key, (saved_at, record) = feedback
            if response_key in responses:
                duplicates += 1
                continue
            try:
                save_reader_feedback(record, response_key=response_key)
            except FileExistsError:
                existing = ATLAS_FEEDBACK_DIR / f"{response_key}.json"
                if existing.is_symlink() or (
                    read_reader_feedback(existing.read_bytes(), atlas_sha256, editions) != feedback
                ):
                    raise ValueError("a different saved file already uses this response key") from None
                duplicates += 1
            else:
                added += 1
            responses[response_key] = (saved_at, record)
        except (KeyError, OSError, OverflowError, RecursionError, TypeError, ValueError) as exc:
            rejected += 1
            st.text(f"{upload.name} · {exc}")
    st.info(f"Import results · {added} added · {duplicates} already saved · {rejected} rejected")


def show_reader_review(atlas_sha256, editions, selected, umap_points, k):
    with st.expander("Reader review"):
        st.write("Compare the same edition in both maps. Save your feedback before choosing another edition.")
        neighbors = {}
        for name, positions in (("MDS", editions), ("UMAP", umap_points)):
            center = positions[selected]

            def distance(identifier):
                point = positions[identifier]
                return hypot(point["x"] - center["x"], point["y"] - center["y"]), identifier

            closest = sorted(positions.keys() - {selected}, key=distance)[:k]
            neighbors[name] = [editions[identifier]["title"] for identifier in closest]
        st.caption("Closest editions on each map across the full atlas")
        st.table(neighbors)

        with st.form(f"atlas_reader_review:{atlas_sha256}:{selected}"):
            neighborhood = st.radio("Which map showed more useful neighbors?", REVIEW_CHOICES, index=None)
            exploration = st.radio("Which map was easier to explore?", REVIEW_CHOICES, index=None)
            notes = st.text_area("What influenced your choices?", max_chars=2000).strip()
            submitted = st.form_submit_button("Save feedback locally")
        if submitted:
            if neighborhood is None and exploration is None and not notes:
                st.warning("Choose a response or enter a note before saving.")
                return
            try:
                destination = save_reader_feedback({
                    "schema_version": 1,
                    "atlas_sha256": atlas_sha256,
                    "edition_id": selected,
                    "edition_title": editions[selected]["title"],
                    "neighborhood_preference": neighborhood,
                    "exploration_preference": exploration,
                    "notes": notes,
                    "saved_at": datetime.now(timezone.utc).isoformat(),
                })
            except OSError as exc:
                st.error(f"Could not save feedback: {exc}")
                return
            st.success(f"Saved feedback to {destination}")


def show_feedback_summary(atlas_sha256, editions):
    with st.expander("Reader feedback summary"):
        try:
            files = sorted(ATLAS_FEEDBACK_DIR.iterdir())
        except FileNotFoundError:
            files = []
        except OSError as exc:
            st.warning(f"Could not read the feedback folder: {exc}")
            return

        responses_by_key = {}
        skipped = 0
        options = (*REVIEW_CHOICES, None)
        for path in files:
            if path.suffix != ".json":
                continue
            try:
                if path.is_symlink():
                    raise ValueError("expected a local feedback file")
                feedback = read_reader_feedback(path.read_bytes(), atlas_sha256, editions)
            except (KeyError, OSError, OverflowError, RecursionError, TypeError, ValueError):
                skipped += 1
            else:
                if feedback is not None:
                    response_key, response = feedback
                    responses_by_key[response_key] = response

        if skipped:
            st.warning(f"Feedback files skipped · {skipped} unreadable or invalid")
        import_reader_feedback(responses_by_key, atlas_sha256, editions)
        responses = list(responses_by_key.values())
        labels = [*REVIEW_CHOICES, "Skipped"]
        neighborhood = Counter(record["neighborhood_preference"] for _, record in responses)
        exploration = Counter(record["exploration_preference"] for _, record in responses)
        counts = {
            "neighborhood_preference": {label: neighborhood[choice] for label, choice in zip(labels, options)},
            "exploration_preference": {label: exploration[choice] for label, choice in zip(labels, options)},
        }
        if not responses:
            st.info("No feedback saved for this atlas export yet.")
        else:
            st.caption(f"Saved responses for this atlas export · {len(responses)}")
            st.table({
                "Response": labels,
                "Neighbor usefulness": list(counts["neighborhood_preference"].values()),
                "Ease of exploration": list(counts["exploration_preference"].values()),
            })
            st.markdown("#### Reader notes")
        notes = [(saved_at, record) for saved_at, record in responses if record["notes"].strip()]
        if responses and not notes:
            st.caption("No written notes in the saved responses.")
        notes_by_edition = {}
        for saved_at, record in sorted(notes, key=lambda item: item[0], reverse=True):
            edition_id = record["edition_id"]
            title = editions[edition_id]["title"]
            st.caption(f"{title} · {saved_at.astimezone(timezone.utc):%Y-%m-%d %H:%M UTC}")
            st.text(record["notes"])
            edition_notes = notes_by_edition.setdefault(edition_id, {"edition_title": title, "notes": []})
            edition_notes["notes"].append({"saved_at": saved_at.isoformat(), "text": record["notes"]})

        report = {
            "schema_version": 1,
            "atlas_sha256": atlas_sha256,
            "response_count": len(responses),
            "skipped_file_count": skipped,
            "preference_counts": counts,
            "notes_by_edition": notes_by_edition,
        }
        st.download_button(
            "Download feedback summary", json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            file_name="atlas_reader_feedback_summary.json", mime="application/json", on_click="ignore",
        )


def show_local_atlas(path):
    st.subheader("Local literary atlas")
    try:
        atlas_bytes = Path(path).read_bytes()
        data = json.loads(atlas_bytes)
        if data["schema_version"] != 1 or not data["editions"]:
            raise ValueError("expected a nonempty version 1 atlas")
        editions = {row["id"]: row for row in data["editions"]}
        retention = f"{data['neighbor_retention']:.0%}"
        k = int(data["neighbors_k"])
        if k < 1:
            raise ValueError("expected a positive neighbor count")
        baseline = data.get("classical_neighbor_retention")
        comparison = (
            f" Classical scaling retains {baseline:.0%} on the same editions."
            if baseline is not None else ""
        )
        umap = data.get("umap")
        if umap is not None:
            atlas_sha256 = sha256(atlas_bytes).hexdigest()
            umap_points = umap["points"]
            if (
                not isinstance(umap_points, dict)
                or umap_points.keys() != editions.keys()
                or type(umap["seed"]) is not int
                or any(
                    not (isfinite(point["x"]) and isfinite(point["y"]))
                    or type(point["neighbors_retained"]) is not int
                    or not 0 <= point["neighbors_retained"] <= k
                    for point in umap_points.values()
                )
            ):
                raise ValueError("expected one valid UMAP point per atlas edition")
            umap_retention = sum(row["neighbors_retained"] for row in umap_points.values()) / (len(editions) * k)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        st.error(f"Could not load the atlas: {exc}")
        return

    if umap is None:
        st.caption(
            f"{len(editions)} local editions. The 2D projection retains {retention} of "
            f"the top {k} neighbors from the full vectors.{comparison} Axes do not represent named themes."
        )
    else:
        st.caption(
            f"{len(editions)} local editions. Both maps compare the same top {k} neighbors from the full vectors. "
            "Each map has its own coordinate scale."
        )
    query = st.text_input("Filter atlas by title", key="atlas_filter").strip().casefold()
    visible = [row for row in editions.values() if query in row["title"].casefold()]
    if not visible:
        st.info("No atlas editions match that title.")
        if umap is not None:
            show_feedback_summary(atlas_sha256, editions)
        return
    choices = [row["id"] for row in visible]
    if st.session_state.get("atlas_edition") not in choices:
        st.session_state["atlas_edition"] = choices[0]

    active = st.session_state["atlas_edition"]

    def draw_map(positions, key):
        def select_point():
            points = st.session_state[key]["selection"]["points"]
            if points and points[-1].get("customdata") in choices:
                st.session_state["atlas_edition"] = points[-1]["customdata"]

        figure = go.Figure(go.Scatter(
            x=[positions[identifier]["x"] for identifier in choices],
            y=[positions[identifier]["y"] for identifier in choices],
            text=[row["title"] for row in visible],
            customdata=choices,
            mode="markers",
            marker={
                "size": [16 if identifier == active else 11 for identifier in choices],
                "color": ["#966427" if identifier == active else "#276050" for identifier in choices],
            },
            hovertemplate="%{text}<extra></extra>",
        ))
        figure.update_layout(
            height=425, clickmode="event+select", margin=dict(l=12, r=12, t=12, b=12),
            xaxis=dict(title="Projection axis 1"), yaxis=dict(title="Projection axis 2", scaleanchor="x"),
        )
        st.plotly_chart(figure, key=key, on_select=select_point, selection_mode="points")

    if umap is None:
        draw_map(editions, "atlas_map")
    else:
        view = st.radio("Atlas view", ("MDS", "UMAP", "Side by side"), horizontal=True, key="atlas_view")
        layouts = [
            ("MDS", "MDS", retention, editions, "atlas_map"),
            ("UMAP", f"UMAP (seed {umap['seed']})", f"{umap_retention:.0%}", umap_points, "atlas_umap"),
        ]
        shown = [layout for layout in layouts if view in ("Side by side", layout[0])]
        panels = st.columns(2) if len(shown) == 2 else [st.container()]
        for panel, (_, name, retained_pct, positions, key) in zip(panels, shown):
            with panel:
                st.markdown(f"#### {name}")
                st.caption(f"{retained_pct} of top-{k} neighbors retained")
                draw_map(positions, key)
    selected = st.selectbox(
        "Atlas edition", choices, key="atlas_edition",
        format_func=lambda identifier: f"{editions[identifier]['title']} ({identifier})",
    )
    edition = editions[selected]
    st.markdown(f"#### {edition['title']}")
    mds_slots = f"{edition['neighbors_retained']}/{k}"
    retained = f"{mds_slots} neighbors retained on the map"
    if umap is not None:
        umap_slots = umap_points[selected]["neighbors_retained"]
        retained = f"Neighbors retained · MDS {mds_slots} · UMAP {umap_slots}/{k}"
    st.caption(f"{edition['passage_count']:,} passages · {retained}")
    st.text(edition["rights_basis"])
    if _web_url(edition["source"]):
        st.link_button("Open atlas edition source", edition["source"])
    else:
        st.text(edition["source"])
    st.table([
        {"Nearest edition": editions[row["id"]]["title"], "Cosine similarity": round(row["cosine"], 3)}
        for row in edition["neighbors"]
    ])
    st.caption("Nearest editions come from the full vectors and can differ from nearby points on the map.")
    if umap is not None:
        show_reader_review(atlas_sha256, editions, selected, umap_points, k)
        show_feedback_summary(atlas_sha256, editions)
