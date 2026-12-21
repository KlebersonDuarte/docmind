from contextlib import nullcontext
from unittest.mock import Mock

import psycopg
import pytest
from fastapi.testclient import TestClient

from docmind import api
from docmind.answer import ABSTENTION, Answer, Citation, GenerationError
from docmind.search import Hit, SearchError

QUESTION = "Quantas chamadas posso fazer por minuto?"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "connect", lambda: nullcontext("connection"))
    return TestClient(api.app, base_url="http://127.0.0.1")


def test_default_source_returns_only_the_cited_paragraph(client, monkeypatch):
    quote = "Cada cliente pode enviar 60 requisições por minuto."
    hit = Hit("limits.md", 2, "API", quote + "\n\nOther paragraph.", 0.2)
    result = Answer("60 por minuto.", (Citation(hit, quote),))
    ask = Mock(return_value=result)
    monkeypatch.setattr(api, "ask", ask)
    response = client.post("/ask", json={"question": f"  {QUESTION}  "})
    ask.assert_called_once_with("connection", QUESTION, "sample")
    assert response.status_code == 200
    assert response.json() == {
        "source": "sample",
        "answer": result.text,
        "abstained": False,
        "citations": [
            {"path": "limits.md", "index": 2, "heading": "API", "quote": quote}
        ],
    }


def test_abstention_keeps_selected_source(client, monkeypatch):
    ask = Mock(return_value=Answer(ABSTENTION, ()))
    monkeypatch.setattr(api, "ask", ask)
    response = client.post("/ask", json={"question": QUESTION, "source": "obsidian"})
    ask.assert_called_once_with("connection", QUESTION, "obsidian")
    assert response.status_code == 200
    assert response.json() == {
        "source": "obsidian",
        "answer": ABSTENTION,
        "abstained": True,
        "citations": [],
    }


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"question": " \t\n"},
        {"question": "x" * 1001},
        {"question": 123},
        {"question": QUESTION, "source": "../private.md"},
        {"question": QUESTION, "path": "private.md"},
    ],
)
def test_invalid_input_never_opens_database_or_echoes_input(client, monkeypatch, body):
    monkeypatch.setattr(api, "connect", lambda: pytest.fail("Unexpected connection"))
    response = client.post("/ask", json=body)
    assert response.status_code == 422
    assert "private.md" not in response.text
    assert QUESTION not in response.text


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (SearchError("private"), 409),
        (GenerationError("private"), 502),
        (psycopg.OperationalError("private"), 503),
        (TimeoutError("private"), 503),
        (FileNotFoundError("private"), 503),
    ],
)
def test_unavailable_evidence_is_not_an_abstention(client, monkeypatch, error, status):
    monkeypatch.setattr(api, "ask", Mock(side_effect=error))
    response = client.post("/ask", json={"question": QUESTION})
    assert response.status_code == status
    assert set(response.json()) == {"detail"}
    assert "private" not in response.text


def test_local_docs_expose_only_the_question_flow(client):
    schema = client.get("/openapi.json").json()
    assert set(schema["paths"]) == {"/ask"}
    assert set(schema["paths"]["/ask"]) == {"post"}
    html = client.get("/docs").text
    assert "DocMind - Swagger UI" in html
    assert "https://" not in html
    for filename in ("swagger-ui-bundle.js", "swagger-ui.css", "favicon-32x32.png"):
        path = f"/swagger/{filename}"
        assert path in html
        assert client.get(path).status_code == 200
    assert client.get("/docs", headers={"Host": "external.invalid"}).status_code == 400
