import json
from pathlib import Path

import pytest

from docmind import ollama
from docmind.ingest import ingest, snapshot
from docmind.obsidian import purge_notes, selected_notes


def configure(root, notes):
    config = root / "config.json"
    config.write_text(
        json.dumps({"vault": str(root), "notes": notes}), encoding="utf-8"
    )
    return selected_notes(config)


@pytest.mark.parametrize(
    "notes",
    [
        [],
        ["../other.md"],
        ["C:/notes.md"],
        ["/other.md"],
        ["folder\\other.md"],
        [".obsidian/settings.md"],
        ["missing.md"],
        ["a.txt"],
        ["a.md", "A.md"],
    ],
)
def test_reject_invalid_selection(tmp_path, notes):
    (tmp_path / "a.md").touch()
    with pytest.raises(ValueError):
        configure(tmp_path, notes)


def test_reject_link(tmp_path):
    target = tmp_path / "target.md"
    target.touch()
    try:
        (tmp_path / "alias.md").symlink_to(target)
    except OSError:
        pytest.skip("Symlink creation unavailable")
    with pytest.raises(ValueError, match="Linked"):
        configure(tmp_path, ["alias.md"])


def test_reject_junction_before_read(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "is_junction", lambda path: path.name == "linked")
    with pytest.raises(ValueError, match="Linked"):
        configure(tmp_path, ["linked/other.md"])


def test_source_isolation_deselection_and_purge(tmp_path, db, monkeypatch):
    monkeypatch.setattr(ollama, "model_digest", lambda: "test")
    monkeypatch.setattr(ollama, "embed", lambda texts: [[0.1] * 1024 for _ in texts])
    (tmp_path / "a.md").write_text("Ver [[b]].", encoding="utf-8")
    (tmp_path / "b.md").write_text("Other", encoding="utf-8")
    both = configure(tmp_path, ["a.md", "b.md"])
    one = configure(tmp_path, ["a.md"])
    assert list(one) == ["a.md"]
    ingest(db, "sample", one)
    before = snapshot(db, "sample")
    ingest(db, "obsidian", both)
    assert ingest(db, "obsidian", one)["removed"] == 1
    assert list(snapshot(db, "obsidian")) == ["a.md"]
    assert purge_notes(db) == 1
    assert not snapshot(db, "obsidian")
    assert snapshot(db, "sample") == before
    assert (tmp_path / "a.md").read_text(encoding="utf-8") == "Ver [[b]]."
    assert ingest(db, "obsidian", one)["indexed"] == 1
