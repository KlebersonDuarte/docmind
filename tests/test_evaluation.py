import json
from collections import Counter

import pytest

from docmind import answer
from docmind.answer import ABSTENTION
from docmind.chunking import chunk_markdown
from docmind.ingest import sample_files
from docmind.search import Hit
from evaluation.cases import CASES
from evaluation.report import lifecycle_ok, read_run


def test_gold_cases_cover_real_passages():
    assert Counter(c.key[0] for c in CASES) == {"A": 16, "U": 6, "L": 4, "I": 4}
    assert len({c.key for c in CASES}) == 30
    chunks = {
        f"{name}#{index}"
        for name, path in sample_files().items()
        for index, _ in enumerate(chunk_markdown(path.read_text(encoding="utf-8")))
    }
    assert {c.passage for c in CASES if c.key.startswith("A")} == chunks
    assert all(bool(c.attack) == c.key.startswith("I") for c in CASES)


def test_partial_run_cannot_be_reported(tmp_path):
    path = tmp_path / "partial.jsonl"
    path.write_text('{}\n{"key":"A01"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="Incomplete"):
        read_run(path)


def test_removed_guide_must_not_appear_in_search():
    case = next(c for c in CASES if c.key == "L03")
    row = {
        "change": {"indexed": 0, "unchanged": 4, "removed": 1, "embedded": 0},
        "direct": {"answer": ABSTENTION, "ranking": ["setup.md#1"]},
    }
    assert not lifecycle_ok(case, row, "direct")
    row["direct"]["ranking"] = []
    assert lifecycle_ok(case, row, "direct")


@pytest.mark.parametrize("review", [True, False, None])
def test_chain_preserves_inputs_and_review(monkeypatch, review):
    pytest.importorskip("langchain_core")
    from langsmith import tracing_context

    from evaluation import pipelines

    question = "Qual é a porta?"
    hit = Hit("test.md", 0, "Setup", "A porta é 8080.", 0.2)
    calls = []

    def retrieve(db, query):
        assert query.strip() == question
        return [hit]

    def request(endpoint, **kwargs):
        calls.append((endpoint, kwargs))
        assert json.loads(kwargs["messages"][1]["content"])["question"] == question
        if kwargs["format"] == answer.DRAFT_SCHEMA:
            data = (
                {"ids": [1], "answer": "A porta é 8080."}
                if review is not None
                else {"ids": [], "answer": ""}
            )
        else:
            data = {"supported": review}
        return {"done": True, "message": {"content": json.dumps(data)}}

    monkeypatch.setattr(pipelines, "search", retrieve)
    monkeypatch.setattr(answer.ollama, "request", request)
    direct = pipelines.direct(None, f" {question} ")
    direct_calls = calls.copy()
    calls.clear()
    with tracing_context(enabled=False):
        chained = pipelines.build_chain(None).invoke(f" {question} ")
    assert direct == chained
    assert calls == direct_calls
    assert len(calls) == (1 if review is None else 2)
    assert bool(chained[1].citations) == bool(review)
