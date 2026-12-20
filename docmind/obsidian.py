import json
import unicodedata
from pathlib import Path


def selected_notes(config: Path) -> dict[str, Path]:
    settings = json.loads(config.read_text(encoding="utf-8-sig"))
    root = Path(settings["vault"])
    notes = settings["notes"]
    if (
        not root.is_absolute()
        or root.as_posix().startswith("//")
        or root.is_symlink()
        or root.is_junction()
    ):
        raise ValueError("Expected a local vault directory")
    root = root.resolve(strict=True)
    if not isinstance(notes, list) or not notes:
        raise ValueError("Select at least one Markdown note")

    files = {}
    seen = set()
    for name in notes:
        if not isinstance(name, str) or not name.lower().endswith(".md"):
            raise ValueError("Expected a Markdown path")
        key = unicodedata.normalize("NFC", name).casefold()
        if key in seen or "\\" in name or ":" in name:
            raise ValueError("Ambiguous note path")
        seen.add(key)
        path = root
        for part in name.split("/"):
            if not part or part.startswith(".") or part.endswith((".", " ")):
                raise ValueError("Invalid path component")
            path /= part
            if path.is_symlink() or path.is_junction():
                raise ValueError("Linked paths are not allowed")
        if not path.is_file() or not path.resolve(strict=True).is_relative_to(root):
            raise ValueError("Unavailable note")
        files[name] = path
    return files


def purge_notes(db) -> int:
    with db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(hashtext('obsidian'))")
        return db.execute("DELETE FROM documents WHERE source = 'obsidian'").rowcount
