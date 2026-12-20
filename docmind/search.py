import hashlib
from dataclasses import dataclass

from psycopg.types.json import Jsonb

from docmind import ollama
from docmind.ingest import ROOT, index_version, sample_files
from docmind.obsidian import selected_notes


class SearchError(Exception):
    """A user-facing error that does not include query or document text."""


@dataclass(frozen=True)
class Hit:
    path: str
    index: int
    heading: str
    content: str
    distance: float

    @property
    def similarity(self) -> float:
        return 1.0 - self.distance


def search(
    db, question: str, source: str = "sample", top_k: int = 5, min_score: float = -1.0
) -> list[Hit]:
    question = question.strip()
    if not 1 <= len(question) <= 1000:
        raise SearchError("Enter a question of 1 to 1000 characters.")
    if source not in ("sample", "obsidian"):
        raise SearchError("Select sample or obsidian.")
    if not 1 <= top_k <= 20 or not -1 <= min_score <= 1:
        raise SearchError("Use top-k from 1 to 20 and a minimum score from -1 to 1.")

    files = (
        sample_files()
        if source == "sample"
        else selected_notes(ROOT / ".local/obsidian.json")
    )
    # Recheck selection and content so a removed or edited note cannot leak stale text.
    hashes = {
        name: hashlib.sha256(path.read_bytes()).hexdigest()
        for name, path in files.items()
    }
    digest = ollama.model_digest()
    vector = ollama.embed([question])[0]
    if ollama.model_digest() != digest:
        raise SearchError("Embedding model changed. Retry after syncing the index.")

    # Validate the entire eligible set in the same snapshot, including rows beyond top-k.
    rows = db.execute(
        """SELECT d.relative_path, c.chunk_idx, c.heading, c.content,
                  c.embedding <=> %s::vector(1024) AS distance,
                  bool_and(c.embedding_model = %s AND
                           d.sha256 = (%s::jsonb ->> d.relative_path)) OVER () AS compatible
           FROM chunks c JOIN documents d ON d.id = c.document_id
           WHERE d.active AND d.source = %s AND d.relative_path = ANY(%s)
           ORDER BY distance, d.relative_path, c.chunk_idx
           LIMIT %s""",
        (vector, index_version(digest), Jsonb(hashes), source, list(files), top_k),
    ).fetchall()
    if rows and not rows[0][-1]:
        command = "ingest" if source == "sample" else "obsidian"
        raise SearchError(
            f"Files or index version changed. Run python -m docmind {command}."
        )
    hits = [Hit(*row[:-1]) for row in rows]
    return [hit for hit in hits if hit.similarity >= min_score]
