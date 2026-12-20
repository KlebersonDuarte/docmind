import json
import math
import os
from http.client import HTTPConnection

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("DOCMIND_TEST_OLLAMA") != "1", reason="Requires local Ollama models"
)


def ollama(endpoint, **payload):
    client = HTTPConnection("127.0.0.1", 11434, timeout=180)
    try:
        client.request(
            "POST",
            f"/api/{endpoint}",
            json.dumps(payload),
            {"Content-Type": "application/json"},
        )
        response = client.getresponse()
        assert response.status == 200, f"Ollama {endpoint} failed ({response.status})"
        return json.load(response)
    finally:
        client.close()


def test_real_embeddings_rank_software_passages(db):
    vectors = ollama(
        "embed",
        model="bge-m3",
        input=[
            "Quantas requisições posso enviar por minuto?",
            "O limite da API é de 60 chamadas por minuto.",
            "Para trocar o tema do editor, abra a aba Aparência.",
        ],
        truncate=False,
    )["embeddings"]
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


def test_local_generation():
    result = ollama(
        "generate",
        model="qwen2.5:7b-instruct",
        prompt="A API aceita 60 chamadas por minuto. Quantas? Responda só com o número.",
        stream=False,
        options={"temperature": 0, "num_predict": 16},
    )
    assert result["done"]
    assert result["response"].strip() == "60"
