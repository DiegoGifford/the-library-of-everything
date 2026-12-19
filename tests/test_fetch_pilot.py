from hashlib import sha256
from io import BytesIO
import json

import pytest

from pipelines.fetch_pilot import stage_pilot


@pytest.fixture
def pilot_files(tmp_path):
    body = b"Original fixture."
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"records": [{
        "path": "work.txt", "raw_sha256": sha256(body).hexdigest(),
        "download_url": "https://example.org/work.txt",
    }]}), encoding="utf-8")
    return manifest, body, tmp_path / "raw"


def test_stages_verified_bytes_and_reuses_them(pilot_files, monkeypatch):
    manifest, body, target = pilot_files
    calls = []

    def response(request, timeout):
        calls.append(request.full_url)
        return BytesIO(body)

    monkeypatch.setattr("pipelines.fetch_pilot.urlopen", response)
    assert stage_pilot(target, manifest) == stage_pilot(target, manifest) == 1
    assert calls == ["https://example.org/work.txt"]
    assert (target / "work.txt").read_bytes() == body
    assert (target / "text_manifest.json").read_bytes() == manifest.read_bytes()


def test_refuses_changed_download_and_preserves_a_local_conflict(pilot_files, monkeypatch):
    manifest, _, target = pilot_files
    monkeypatch.setattr("pipelines.fetch_pilot.urlopen", lambda *args, **kwargs: BytesIO(b"Unexpected bytes"))
    with pytest.raises(ValueError, match="differs from the pinned"):
        stage_pilot(target, manifest)
    assert not list(target.iterdir())
    local = target / "work.txt"
    local.write_bytes(b"A local revision")
    with pytest.raises(ValueError, match="differs from the pinned"):
        stage_pilot(target, manifest)
    assert local.read_bytes() == b"A local revision"
