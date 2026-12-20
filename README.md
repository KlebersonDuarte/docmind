# DocMind

Local retrieval-augmented question answering for software documentation in Brazilian Portuguese.

The goal is to answer a question, show its supporting Markdown passages and abstain when evidence is insufficient. The first corpus will contain five synthetic engineering guides. Personal notes require explicit selection and stay local.

## Roadmap

1. Verify PostgreSQL with pgvector and both local Ollama models.
2. Index Markdown sections and handle document changes.
3. Inspect exact cosine retrieval independently of generation.
4. Generate answers and validate citations.
5. Evaluate 30 cases and compare direct orchestration with LangChain.
6. Expose the same question flow through local FastAPI and Swagger UI.

## Stage 1 · Local infrastructure

Use Python 3.12–3.14 with uv, Docker Compose v2 and Ollama. The following PowerShell commands assume Docker and Ollama are running. If Ollama is offline, run `ollama serve` in another terminal on its default loopback address.

```powershell
python -m uv sync --locked
python scripts/setup_secrets.py
docker compose up -d --wait
ollama pull bge-m3
ollama pull qwen2.5:7b-instruct
```

The model downloads total about 6 GB. PostgreSQL listens on loopback port 55432. The first start of an empty volume applies [the schema](db/init.sql). Keep the generated files in `.local/` with that volume. The setup script preserves existing credentials. Regenerating them will not change passwords inside an initialized database.

### Verify

```powershell
python -m uv run --locked ruff check .
python -m uv run --locked ruff format --check .
$env:DOCMIND_TEST_OLLAMA = "1"
python -m uv run --locked pytest -q -s
```

Expect seven passes. Five database checks cover constraints, cascading deletion, vector distance and restricted privileges. Tests use transactions that roll back. Two opt-in checks compare BGE-M3 cosine distances for synthetic Portuguese text and ask Qwen for a known number. A smaller distance indicates a closer match. These probes do not measure RAG accuracy. CI runs the database tests without downloading models.

If a check fails, use `docker compose ps` to confirm database health and `ollama list` to check both model tags. For a database authentication failure, check the original local credentials before making changes. No vault access or document ingestion is required.
