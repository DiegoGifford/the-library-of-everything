"""Build an allowlisted static site archive, optionally with atlas metadata."""

import argparse
import json
from math import isfinite
from os import link
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SITE_FILES = (
    "LICENSE", "index.html", "atlas.html", "web/styles.css", "web/app.js", "web/atlas.js",
    "web/assets/reading-room.webp", "web/assets/bookplates.webp", "data/sample/books.csv",
)
ATLAS_PATH = "data/atlas.json"
ATLAS_MARKER = b'data-atlas-url=""'


def number(value):
    return type(value) in (float, int) and isfinite(value)


def point(row, k):
    x, y, retained = row["x"], row["y"], row["neighbors_retained"]
    if not (number(x) and number(y) and type(retained) is int and 0 <= retained <= k):
        raise ValueError("invalid atlas point")
    return {"x": x, "y": y, "neighbors_retained": retained}


def browser_atlas(data):
    projection, k, rows = data["projection"], data["neighbors_k"], data["editions"]
    if (
        type(data["schema_version"]) is not int or data["schema_version"] != 1
        or projection not in ("classical-mds-unit-chord-v1", "metric-mds-squared-unit-chord-v1")
        or not isinstance(rows, list) or type(k) is not int or not 1 <= k < len(rows)
    ):
        raise ValueError("expected a version 1 atlas export")

    editions = {}
    for row in rows:
        edition = {key: row[key] for key in ("id", "title", "source", "rights_basis", "passage_count")}
        identifier = edition["id"]
        if (
            not all(isinstance(edition[key], str) for key in ("id", "title", "source", "rights_basis"))
            or not identifier.strip() or identifier in editions or not edition["title"].strip()
            or type(edition["passage_count"]) is not int or not 0 <= edition["passage_count"] < 2**53
        ):
            raise ValueError("malformed or duplicate atlas edition")
        editions[identifier] = {**edition, **point(row, k), "neighbors": []}

    for row in rows:
        neighbors = row["neighbors"]
        if not isinstance(neighbors, list) or len(neighbors) != k:
            raise ValueError("invalid edition neighbor list")
        seen = {row["id"]}
        for neighbor in neighbors:
            identifier, cosine = neighbor["id"], neighbor["cosine"]
            if identifier not in editions or identifier in seen or not number(cosine) or abs(cosine) > 1:
                raise ValueError("invalid edition neighbor list")
            editions[row["id"]]["neighbors"].append({"id": identifier, "cosine": cosine})
            seen.add(identifier)

    result = {
        "schema_version": 1, "projection": projection, "neighbors_k": k,
        "neighbor_retention": sum(row["neighbors_retained"] for row in editions.values()) / (len(rows) * k),
        "editions": list(editions.values()),
    }
    for key in ("embedding_method", "model_revision", "corpus_sha256", "work_vectors_sha256"):
        if key in data:
            if not isinstance(data[key], str):
                raise ValueError(f"invalid atlas {key}")
            result[key] = data[key]
    if data.get("umap") is not None:
        umap = data["umap"]
        points, seed = umap["points"], umap["seed"]
        if not isinstance(points, dict) or points.keys() != editions.keys() or type(seed) is not int or abs(seed) >= 2**53:
            raise ValueError("the UMAP layout must cover the same editions as MDS and specify a valid seed")
        result["umap"] = {"seed": seed, "points": {key: point(points[key], k) for key in editions}}
    return result


def build_site(output, atlas=None):
    metadata = None
    if atlas is not None:
        metadata = browser_atlas(json.loads(atlas.read_text(encoding="utf-8")))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as staging:
        staged = Path(staging) / "site.zip"
        with ZipFile(staged, "w") as site:
            for name in SITE_FILES:
                contents = (ROOT / name).read_bytes()
                if name == "atlas.html" and metadata is not None:
                    if contents.count(ATLAS_MARKER) != 1:
                        raise ValueError("atlas.html must have one empty data-atlas-url attribute")
                    contents = contents.replace(ATLAS_MARKER, f'data-atlas-url="{ATLAS_PATH}"'.encode())
                site.writestr(ZipInfo(name), contents, compress_type=ZIP_DEFLATED)
            if metadata is not None:
                contents = json.dumps(metadata, ensure_ascii=False, allow_nan=False).encode()
                site.writestr(ZipInfo(ATLAS_PATH), contents, compress_type=ZIP_DEFLATED)
        link(staged, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new ZIP archive path")
    parser.add_argument("--atlas", type=Path, help="optional local atlas export to preview")
    args = parser.parse_args()
    try:
        build_site(args.output, args.atlas)
    except (AttributeError, KeyError, OSError, OverflowError, TypeError, ValueError) as exc:
        parser.exit(1, f"Site build failed: {exc}\n")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
