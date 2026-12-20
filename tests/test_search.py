import math

import pytest

from docmind import ollama
from docmind.__main__ import print_hits
from docmind.ingest import ingest
from docmind.search import Hit, SearchError, search


def test_display_scores_and_strip_escape_sequences(capsys):
    print_hits("sample", [Hit("a.md", 1, "Quota", "60\x1b[2J", 0.25)])
    output = capsys.readouterr().out
    assert "[sample/a.md#1] Quota" in output
    assert "similarity=0.750000 distance=0.250000" in output
    assert "\x1b" not in output


def vector(x, y):
    return [float(x), float(y)] + [0.0] * 1022


@pytest.fixture
def corpus(db, tmp_path, monkeypatch):
    texts = {
        "a.md": "aligned",
        "b.md": "near",
        "c.md": "orthogonal",
        "d.md": "opposite",
        "e.md": "aligned",
    }
    vectors = {
        "aligned": vector(2, 0),
        "near": vector(3, 4),
        "orthogonal": vector(0, 1),
        "opposite": vector(-1, 0),
        "question": vector(1, 0),
    }
    files = {}
    for name, text in texts.items():
        files[name] = tmp_path / name
        files[name].write_text(text, encoding="utf-8")
    monkeypatch.setattr(ollama, "model_digest", lambda: "test")
    monkeypatch.setattr(ollama, "embed", lambda inputs: [vectors[i] for i in inputs])
    monkeypatch.setattr("docmind.search.sample_files", lambda: files)
    ingest(db, "sample", files)
    return files


def test_exact_cosine_and_stable_ties(db, corpus):
    hits = search(db, " question ")
    assert [hit.path for hit in hits] == ["a.md", "e.md", "b.md", "c.md", "d.md"]
    assert [hit.distance for hit in hits] == pytest.approx([0, 0, 0.4, 1, 2])
    assert [hit.similarity for hit in hits] == pytest.approx([1, 1, 0.6, 0, -1])
    assert [hit.path for hit in search(db, "question", min_score=0.7)] == [
        "a.md",
        "e.md",
    ]


def test_filter_before_limit_and_no_fallback(db, corpus, monkeypatch):
    ingest(db, "obsidian", corpus)
    monkeypatch.setattr(
        "docmind.search.selected_notes", lambda _: {"b.md": corpus["b.md"]}
    )
    db.execute("UPDATE documents SET active = false WHERE source = 'sample'")
    assert search(db, "question") == []
    hits = search(db, "question", source="obsidian", top_k=1)
    assert [(hit.path, hit.content) for hit in hits] == [("b.md", "near")]
    assert search(db, "question", source="obsidian", min_score=0.9) == []


def test_version_mismatch_outside_top_k(db, corpus):
    db.execute(
        """UPDATE chunks SET embedding_model = 'obsolete' WHERE document_id IN
           (SELECT id FROM documents WHERE source='sample' AND relative_path='d.md')"""
    )
    with pytest.raises(SearchError, match="index version"):
        search(db, "question", top_k=1)


def test_changed_file_blocks_stale_results(db, corpus):
    corpus["a.md"].write_text("revised", encoding="utf-8")
    with pytest.raises(SearchError, match="ingest"):
        search(db, "question")


def test_model_change_during_query(db, corpus, monkeypatch):
    digests = iter(["test", "other"])
    monkeypatch.setattr(ollama, "model_digest", lambda: next(digests))
    with pytest.raises(SearchError, match="Embedding model changed"):
        search(db, "question")


@pytest.mark.parametrize(
    "options",
    [
        {"question": "   "},
        {"question": "x" * 1001},
        {"source": "all"},
        {"top_k": 0},
        {"top_k": 21},
        {"min_score": math.nan},
        {"min_score": 1.1},
    ],
)
def test_invalid_search_rejected_before_io(options):
    with pytest.raises(SearchError):
        search(None, **{"question": "question", **options})
