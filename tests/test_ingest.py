import psycopg
import pytest

from docmind import ollama
from docmind.ingest import ingest, snapshot


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(ollama, "model_digest", lambda: "test-digest")
    monkeypatch.setattr(ollama, "embed", lambda texts: [[1.0] * 1024 for _ in texts])
    path = tmp_path / "a.md"
    path.write_text("# A\nFirst\n# B\nSecond", encoding="utf-8")
    return {"a.md": path}


def test_reindex_and_model_change(db, inputs, monkeypatch):
    assert ingest(db, "sample", inputs)["embedded"] == 2
    assert ingest(db, "sample", inputs)["unchanged"] == 1
    inputs["a.md"].write_text("Updated", encoding="utf-8")
    assert ingest(db, "sample", inputs)["embedded"] == 1
    assert db.execute(
        """SELECT content FROM chunks c JOIN documents d ON d.id = c.document_id
           WHERE source = 'sample' AND relative_path = 'a.md'"""
    ).fetchall() == [("Updated",)]
    monkeypatch.setattr(ollama, "model_digest", lambda: "other-digest")
    assert ingest(db, "sample", inputs)["embedded"] == 1


def test_failed_scan_preserves_previous_index(db, inputs):
    ingest(db, "sample", inputs)
    before = snapshot(db, "sample")
    path = inputs["a.md"]
    path.write_text("New content", encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        ingest(db, "sample", {**inputs, "missing.md": path.with_name("missing.md")})
    assert snapshot(db, "sample") == before


def test_failed_insert_restores_old_passages(db, inputs, monkeypatch):
    ingest(db, "sample", inputs)
    before = snapshot(db, "sample")
    inputs["a.md"].write_text("Replacement", encoding="utf-8")
    monkeypatch.setattr(ollama, "embed", lambda texts: [[1.0]])
    with pytest.raises(psycopg.DataError):
        ingest(db, "sample", inputs)
    assert snapshot(db, "sample") == before
    assert db.execute(
        """SELECT content FROM chunks c JOIN documents d ON d.id = c.document_id
           WHERE source = 'sample' AND relative_path = 'a.md' ORDER BY chunk_idx"""
    ).fetchall() == [("First",), ("Second",)]


def test_model_swap_aborts_before_write(db, inputs, monkeypatch):
    digests = iter(["old", "new"])
    monkeypatch.setattr(ollama, "model_digest", lambda: next(digests))
    before = snapshot(db, "sample")
    with pytest.raises(RuntimeError, match="model changed"):
        ingest(db, "sample", inputs)
    assert snapshot(db, "sample") == before


@pytest.mark.parametrize(
    "vectors",
    [[], [[1]], [[0] * 1024], [[float("nan")] * 1024], [[True] * 1024], [None]],
)
def test_invalid_embeddings(monkeypatch, vectors):
    monkeypatch.setattr(ollama, "request", lambda *a, **kw: {"embeddings": vectors})
    with pytest.raises(ValueError):
        ollama.embed(["test"])
