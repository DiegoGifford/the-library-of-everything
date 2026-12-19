"""Stage checksum-pinned Project Gutenberg files from a reviewed manifest."""

import argparse
from hashlib import sha256
import json
from os import link
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen


MANIFEST = Path(__file__).resolve().parents[1] / "data/pilot/text_manifest.json"
MAX_BYTES = 3_000_000


def verify(data, digest, path):
    if len(data) > MAX_BYTES or sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name} differs from the pinned pilot copy")


def stage_pilot(output_dir, manifest_path=MANIFEST):
    manifest_bytes = manifest_path.read_bytes()
    records = json.loads(manifest_bytes)["records"]
    output_dir.mkdir(parents=True, exist_ok=True)
    files = [(output_dir / "text_manifest.json", sha256(manifest_bytes).hexdigest(), None)]
    for record in records:
        name = record["path"]
        if Path(name).name != name or not name.endswith(".txt"):
            raise ValueError("pilot source paths must be plain .txt filenames")
        files.append((output_dir / name, record["raw_sha256"], record["download_url"]))

    # Catch local conflicts before fetching any missing files.
    for path, digest, _ in files:
        if path.is_symlink():
            raise ValueError(f"{path.name} is a symbolic link")
        if path.exists():
            with path.open("rb") as source:
                verify(source.read(MAX_BYTES + 1), digest, path)

    for path, digest, url in [*files[1:], files[0]]:
        if path.exists():
            continue
        data = manifest_bytes
        if url is not None:
            request = Request(url, headers={"User-Agent": "LibraryOfEverything/0.1 (local ebook research)"})
            with urlopen(request, timeout=20) as response:
                data = response.read(MAX_BYTES + 1)
        verify(data, digest, path)
        with TemporaryDirectory(dir=output_dir) as staging:
            temporary = Path(staging) / path.name
            temporary.write_bytes(data)
            link(temporary, path)
    return len(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/pilot"))
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    args = parser.parse_args()
    try:
        count = stage_pilot(args.output_dir, args.manifest)
    except (KeyError, OSError, ValueError) as exc:
        raise SystemExit(f"Pilot staging failed: {exc}") from exc
    print(f"Verified {count} pilot files in {args.output_dir}")


if __name__ == "__main__":
    main()
