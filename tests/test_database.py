from uuid import uuid4

import psycopg
import pytest


def add_document(db, path, source="sample"):
    return db.execute(
        """INSERT INTO documents (source, relative_path, sha256)
           VALUES (%s, %s, %s) RETURNING id""",
        (source, path, "a" * 64),
    ).fetchone()[0]


@pytest.fixture
def document(db):
    return add_document(db, f"{uuid4()}.md")


def add_chunk(db, document, vector):
    db.execute(
        """INSERT INTO chunks
           (document_id, chunk_idx, heading, content, embedding, embedding_model)
           VALUES (%s, 0, 'Setup', 'Instalação local', %s::vector, 'test')""",
        (document, vector),
    )


def test_path_is_unique_within_source(db):
    path = f"{uuid4()}.md"
    add_document(db, path)
    add_document(db, path, "obsidian")
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_document(db, path)


def test_vector_round_trip_and_cascade(db, document):
    vector = [1.0] + [0.0] * 1023
    add_chunk(db, document, vector)
    distance = db.execute(
        "SELECT embedding <=> %s::vector FROM chunks WHERE document_id = %s",
        (vector, document),
    ).fetchone()[0]
    assert distance == pytest.approx(0)
    db.execute("DELETE FROM documents WHERE id = %s", (document,))
    assert not db.execute(
        "SELECT 1 FROM chunks WHERE document_id = %s", (document,)
    ).fetchone()


def test_wrong_dimension_is_rejected(db, document):
    with pytest.raises(psycopg.DataError):
        add_chunk(db, document, [1.0, 0.0])


def test_duplicate_chunk_is_rejected(db, document):
    add_chunk(db, document, [1.0] * 1024)
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_chunk(db, document, [1.0] * 1024)


def test_application_cannot_create_tables(db):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        db.execute("CREATE TABLE forbidden_probe (id int)")
