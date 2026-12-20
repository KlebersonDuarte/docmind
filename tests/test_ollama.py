import math
import os

import pytest

from docmind.ingest import ingest, sample_files
from docmind.ollama import embed, request
from docmind.search import search

pytestmark = pytest.mark.skipif(
    os.getenv("DOCMIND_TEST_OLLAMA") != "1", reason="Requires local Ollama models"
)


def test_real_embeddings_rank_software_passages(db):
    vectors = embed(
        [
            "Quantas requisições posso enviar por minuto?",
            "O limite da API é de 60 chamadas por minuto.",
            "Para trocar o tema do editor, abra a aba Aparência.",
        ],
    )
    question, relevant, unrelated = vectors
    for vector in vectors:
        assert len(vector) == 1024
        assert all(math.isfinite(value) for value in vector)
    near, far = db.execute(
        """SELECT %s::vector(1024) <=> %s::vector(1024),
                  %s::vector(1024) <=> %s::vector(1024)""",
        (question, relevant, question, unrelated),
    ).fetchone()
    assert near < far
    print(f"Cosine distances: relevant={near:.4f}, unrelated={far:.4f}")


def test_real_search_matches_python_cosine(db):
    ingest(db, "sample", sample_files())
    question = "Quantas chamadas posso fazer por minuto?"
    hits = search(db, question, top_k=3)
    assert (hits[0].path, hits[0].index) == ("api-limits.md", 0)
    query, passage = embed([question, f"{hits[0].heading}\n\n{hits[0].content}"])
    expected = math.sumprod(query, passage) / (
        math.hypot(*query) * math.hypot(*passage)
    )
    assert hits[0].similarity == pytest.approx(expected, abs=1e-5)


def test_local_generation():
    result = request(
        "generate",
        model="qwen2.5:7b-instruct",
        prompt="A API aceita 60 chamadas por minuto. Quantas? Responda só com o número.",
        stream=False,
        options={"temperature": 0, "num_predict": 16},
    )
    assert result["done"]
    assert result["response"].strip() == "60"
