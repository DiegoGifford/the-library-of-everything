from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import pytest

from pipelines.audit_corpus import audit_corpus
from pipelines.process_texts import WORD, build_corpus, clean_text


@pytest.fixture
def local_text_manifest(tmp_path):
    def write(text, text_format="plain", **overrides):
        raw = text.encode("utf-8")
        (tmp_path / "fixture.txt").write_bytes(raw)
        path = tmp_path / "manifest.json"
        path.write_text(json.dumps({"records": [{
            "id": "fixture",
            "title": "Automated test fixture",
            "path": "fixture.txt",
            "format": text_format,
            "source": "Original test text",
            "rights_basis": "Authored for this automated test",
            "raw_sha256": sha256(raw).hexdigest(),
            **overrides,
        }]}), encoding="utf-8")
        return path

    return write


def test_audit_checks_coverage_and_reports_opening_signals(local_text_manifest):
    corpus = build_corpus(local_text_manifest("Contents\n\n[Transcriber’s Note: Original fixture.]\n\nA river."))
    second = dict(corpus["documents"][0], id="duplicate")
    second["passages"] = [dict(row, id=row["id"].replace("fixture:", "duplicate:", 1)) for row in second["passages"]]
    corpus["documents"].append(second)

    report = audit_corpus(json.dumps(corpus).encode())
    assert report["edition_count"] == report["passage_count"] == 2
    assert report["exact_text_duplicates"] == [["fixture", "duplicate"]]
    assert report["editions"][0]["first_passage_signals"] == ["contents_heading", "transcriber_note"]
    assert "text" not in report["editions"][0]

    second["passages"][0]["start"] = 0.0
    with pytest.raises(ValueError, match="duplicate: passage IDs or offsets"):
        audit_corpus(json.dumps(corpus).encode())
    second["passages"][0]["start"] = 0
    second["passages"][0]["end"] -= 1
    with pytest.raises(ValueError, match="duplicate: passage IDs or offsets"):
        audit_corpus(json.dumps(corpus).encode())


def test_preserves_content_and_indexes_overlapping_offsets(local_text_manifest):
    body = "Écho. " + " ".join(["river"] * 201) + " ECHO!"
    raw = (
        "\ufeffHeader\r\n*** START OF THE PROJECT GUTENBERG EBOOK TEST ***\r\n"
        + body + "\r\n*** END OF THE PROJECT GUTENBERG EBOOK TEST ***\r\nFooter"
    )
    manifest = local_text_manifest(raw, "gutenberg")
    corpus = build_corpus(manifest)
    document = corpus["documents"][0]
    first, second = document["passages"]
    assert document["text"] == body
    assert document["word_count"] == 203
    assert document["vocabulary_size"] == 3
    assert first["start"] == 0
    assert second["end"] == len(body)
    assert len(WORD.findall(body[second["start"]:first["end"]])) == 40
    assert first["id"] != second["id"]
    assert build_corpus(manifest) == corpus


def test_audit_flags_gutenberg_edition_navigation(local_text_manifest):
    text = "There are several editions of this ebook in the Project Gutenberg\ncollection.\n\nA river."
    corpus = build_corpus(local_text_manifest(text))
    report = audit_corpus(json.dumps(corpus).encode())
    assert report["editions"][0]["first_passage_signals"] == ["edition_navigation"]
    assert corpus["documents"][0]["text"] == text


def test_alternate_passage_size_preserves_text_and_uses_its_own_windows(local_text_manifest, tmp_path):
    manifest = local_text_manifest("Écho. " + "river " * 219 + "stone.")
    output = tmp_path / "shorter.json"
    subprocess.run(
        [sys.executable, "-m", "pipelines.process_texts", str(manifest),
         "--passage-words", "160", "--output", str(output)],
        check=True, capture_output=True,
    )
    baseline = build_corpus(manifest)
    shorter = json.loads(output.read_bytes())
    original, document = baseline["documents"][0], shorter["documents"][0]
    first, second = document["passages"]
    assert baseline["passage_words"] == 200
    assert shorter["passage_words"] == 160 and shorter["overlap_words"] == 40
    assert document["text"] == original["text"]
    assert document["clean_sha256"] == original["clean_sha256"]
    assert first["id"] != original["passages"][0]["id"]
    assert len(WORD.findall(document["text"][:first["end"]])) == 160
    assert len(WORD.findall(document["text"][second["start"]:first["end"]])) == 40
    assert audit_corpus(output.read_bytes())["passage_count"] == 2
    with pytest.raises(ValueError, match="greater than the 40-word overlap"):
        build_corpus(manifest, passage_words=40)


@pytest.mark.parametrize("value, message", [
    ({"path": "../other.txt"}, "within its directory"),
    ({"raw_sha256": "stale"}, "does not match"),
    ({"rights_basis": ""}, "required strings"),
])
def test_rejects_untraceable_input(local_text_manifest, value, message):
    with pytest.raises(ValueError, match=message):
        build_corpus(local_text_manifest("Original test text.", **value))


def test_gutenberg_requires_both_markers():
    with pytest.raises(ValueError, match="START marker"):
        clean_text(b"*** START OF THE PROJECT GUTENBERG EBOOK TEST ***\nBody", "gutenberg")


def test_command_builds_identical_outputs_and_keeps_existing_output(local_text_manifest, tmp_path):
    manifest = local_text_manifest("River and stone.\n\nA second paragraph.")
    command = [
        sys.executable, str(Path(__file__).resolve().parents[1] / "pipelines/process_texts.py"),
        str(manifest), "--output",
    ]
    paths = [tmp_path / "first.json", tmp_path / "second.json"]
    for path in paths:
        subprocess.run([*command, str(path)], check=True, capture_output=True)
    expected = paths[0].read_bytes()
    assert paths[1].read_bytes() == expected
    retry = subprocess.run([*command, str(paths[0])], capture_output=True, text=True)
    assert retry.returncode == 1
    assert paths[0].read_bytes() == expected
