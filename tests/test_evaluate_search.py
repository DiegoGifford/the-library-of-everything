import json
import sys
from hashlib import sha256
from math import log2

import pytest

from pipelines import evaluate_search
from pipelines.evaluate_search import evaluate, main


@pytest.fixture
def inputs():
    values = [("direct", "river reeds"), ("related", "river town bridge")]
    corpus = {"schema_version": 1, "documents": [
        {"id": name, "title": name, "text": text, "passages": [
            {"id": name, "start": 0, "end": len(text)},
        ]}
        for name, text in values
    ]}
    benchmark = {"queries": [
        {"id": "scene", "query": "river reeds", "judgments": {"direct": 2, "related": 3}},
        {"id": "partial", "query": "reeds", "judgments": {"direct": 1}},
    ]}
    return corpus, benchmark


def test_precision_and_graded_ranking_with_short_results(inputs):
    result = evaluate(*inputs, 2)
    scene, partial = result["queries"]
    assert scene["retrieved_passage_ids"] == ["direct", "related"]
    assert scene["precision_at_k"] == 1
    assert scene["ndcg_at_k"] == pytest.approx((3 + 7 / log2(3)) / (7 + 3 / log2(3)))
    assert partial["precision_at_k"] == partial["judged_at_k"] == 0.5
    assert partial["ndcg_at_k"] == 1
    assert result["mean_precision_at_k"] == 0.75


def test_retrieval_only_generates_candidates_without_scores_or_positive_judgments(inputs):
    corpus, benchmark = inputs
    benchmark["queries"][0]["judgments"] = {}
    result = evaluate(corpus, benchmark, 2, retrieval_only=True)
    assert set(result) == {"method", "k", "queries"}
    assert result["queries"][0] == {
        "id": "scene", "query": "river reeds", "retrieved_passage_ids": ["direct", "related"],
    }
    with pytest.raises(ValueError, match="one relevant passage"):
        evaluate(corpus, benchmark, 2)


def test_evaluation_builds_a_single_lexical_index_for_all_queries(inputs, monkeypatch):
    builds = []
    build_index = evaluate_search.build_search_index

    def counted(corpus):
        builds.append(corpus)
        return build_index(corpus)

    monkeypatch.setattr(evaluate_search, "build_search_index", counted)
    result = evaluate(*inputs, 2)
    assert builds == [inputs[0]]
    assert len(result["queries"]) == 2


def test_require_judged_distinguishes_missing_and_explicit_zero_grades(inputs):
    corpus, benchmark = inputs
    grades = benchmark["queries"][0]["judgments"]
    del grades["related"]
    with pytest.raises(ValueError, match="query scene has unjudged retrieved passages: related"):
        evaluate(corpus, benchmark, 2, require_judged=True)

    grades["related"] = 0
    result = evaluate(corpus, benchmark, 2, require_judged=True)
    assert result["queries"][0]["judged_at_k"] == 1
    assert result["queries"][0]["precision_at_k"] == 0.5
    assert result["queries"][1]["retrieved_passage_ids"] == ["direct"]


def test_cli_checks_judgments_corpus_fingerprint(inputs, tmp_path, monkeypatch, capsys):
    corpus, benchmark = inputs
    corpus_path, benchmark_path = tmp_path / "corpus.json", tmp_path / "judgments.json"
    raw = json.dumps(corpus).encode()
    corpus_path.write_bytes(raw)
    benchmark_path.write_text(json.dumps({**benchmark, "corpus_sha256": sha256(raw).hexdigest()}))
    monkeypatch.setattr(sys, "argv", ["evaluate_search", str(corpus_path), str(benchmark_path), "--k", "2", "--require-judged"])
    main()
    assert json.loads(capsys.readouterr().out)["queries"][0]["judged_at_k"] == 1
    corpus_path.write_bytes(raw + b"\n")
    with pytest.raises(SystemExit, match="judgments were created from a different corpus"):
        main()
    assert not capsys.readouterr().out


@pytest.mark.parametrize(("judgments", "message"), [
    ({"missing": 2}, "unknown passages"),
    ({"direct": 0}, "one relevant passage"),
    ({"direct": True}, "integer judgments"),
])
def test_rejects_incompatible_benchmarks(inputs, judgments, message):
    corpus, benchmark = inputs
    benchmark["queries"][0]["judgments"] = judgments
    with pytest.raises(ValueError, match=message):
        evaluate(corpus, benchmark, 5)
