import hashlib
from dataclasses import dataclass
from datetime import datetime
from itertools import batched
from pathlib import Path

import psycopg

from docmind import ollama
from docmind.chunking import MAX_CHARS, OVERLAP, chunk_markdown

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ("api-limits", "authentication", "deployment", "setup", "troubleshooting")


def connect():
    return psycopg.connect(
        host="127.0.0.1",
        port=55432,
        dbname="docmind",
        user="docmind_app",
        password=(ROOT / ".local/app_password").read_text(encoding="ascii").strip(),
        connect_timeout=15,
        autocommit=True,
    )


def sample_files() -> dict[str, Path]:
    files = {}
    for name in GUIDES:
        path = ROOT / "guides" / f"{name}.md"
        if (
            path.is_symlink()
            or not path.is_file()
            or not path.resolve().is_relative_to(ROOT / "guides")
        ):
            raise ValueError("Invalid sample guide")
        files[path.name] = path
    return files


@dataclass(frozen=True)
class IndexState:
    checksum: str
    updated_at: datetime
    version: str | None
    active: bool


def snapshot(db, source) -> dict[str, IndexState]:
    rows = db.execute(
        """SELECT d.relative_path, d.sha256, d.updated_at,
                  CASE WHEN count(DISTINCT c.embedding_model) = 1
                       THEN min(c.embedding_model) END, d.active
           FROM documents d LEFT JOIN chunks c ON c.document_id = d.id
           WHERE d.source = %s GROUP BY d.id""",
        (source,),
    )
    return {path: IndexState(*state) for path, *state in rows}


def index_version(digest: str) -> str:
    return f"{ollama.MODEL}@{digest}/markdown-v1-{MAX_CHARS}-{OVERLAP}"


def ingest(db, source: str, files: dict[str, Path]) -> dict[str, int]:
    if not files:
        raise ValueError("Refusing an empty input set")
    digest = ollama.model_digest()
    version = index_version(digest)
    previous = snapshot(db, source)
    changes = {}
    for name, path in files.items():
        data = path.read_bytes()
        checksum = hashlib.sha256(data).hexdigest()
        state = previous.get(name)
        if (
            state
            and state.active
            and state.checksum == checksum
            and state.version == version
        ):
            continue
        chunks = chunk_markdown(data.decode("utf-8-sig"))
        vectors = []
        for batch in batched(chunks, 16):
            vectors.extend(ollama.embed([chunk.embedding_input for chunk in batch]))
        changes[name] = (checksum, list(zip(chunks, vectors, strict=True)))

    if changes and ollama.model_digest() != digest:
        raise RuntimeError("Embedding model changed during ingestion")
    removed = previous.keys() - files.keys()
    with db.transaction(), db.cursor() as cursor:
        # Serialize writers per source only after the slower model calls finish.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (source,))
        if snapshot(db, source) != previous:
            raise RuntimeError("Concurrent index change")
        for name, (checksum, pairs) in changes.items():
            document_id = cursor.execute(
                """INSERT INTO documents (source, relative_path, sha256)
                   VALUES (%s, %s, %s)
                   ON CONFLICT (source, relative_path) DO UPDATE
                   SET sha256 = excluded.sha256, updated_at = now(), active = true
                   RETURNING id""",
                (source, name, checksum),
            ).fetchone()[0]
            cursor.execute("DELETE FROM chunks WHERE document_id = %s", (document_id,))
            cursor.executemany(
                """INSERT INTO chunks
                   (document_id, chunk_idx, heading, content, embedding, embedding_model)
                   VALUES (%s, %s, %s, %s, %s::vector, %s)""",
                [
                    (document_id, i, part.heading, part.content, vector, version)
                    for i, (part, vector) in enumerate(pairs)
                ],
            )
        if removed:
            cursor.execute(
                "DELETE FROM documents WHERE source = %s AND relative_path = ANY(%s)",
                (source, list(removed)),
            )
    return {
        "indexed": len(changes),
        "unchanged": len(files) - len(changes),
        "removed": len(removed),
        "embedded": sum(len(parts) for _, parts in changes.values()),
    }
