# DocMind

Local retrieval-augmented question answering for software documentation in Brazilian Portuguese.

The goal is to answer a question, show its supporting Markdown passages and abstain when evidence is insufficient. The first corpus contains five synthetic engineering guides. Personal notes require explicit selection and stay local.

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
python -m uv run --locked python -m pytest -q -rs
```

Tests cover the database, Markdown splitting, model validation, rollback and vault selection. Database tests run inside transactions that roll back. Two opt-in checks compare BGE-M3 cosine distances for synthetic Portuguese text and ask Qwen for a known number. A smaller distance indicates a closer match. These probes do not measure RAG accuracy. CI runs deterministic tests without downloading models. Windows may skip the symlink test when link creation is restricted.

If a check fails, use `docker compose ps` to confirm database health and `ollama list` to check both model tags. For a database authentication failure, check the original local credentials before making changes. No vault access or document ingestion is required.

## Stage 2 · Index Markdown

Run these commands from the checkout after setup. Preview reads only the five [Lume guides](guides/) and works offline. Ingestion uses the local Ollama embedding endpoint and PostgreSQL. Qwen is not involved.

```powershell
python -m uv run --locked python -m docmind preview
python -m uv run --locked python -m docmind ingest
python -m uv run --locked python -m docmind ingest
```

The first run on a fresh database reports `indexed=5` and `embedded=15`. The next reports `unchanged=5` and `embedded=0`.

### From a section to a vector

The [API guide](guides/api-limits.md) has three sections. Its first passage combines the heading path “Limites da API do Lume > Requisições por minuto” with the quota text. Retry behavior and pagination get their own vectors.

1. Parse UTF-8 Markdown with markdown-it-py. Ignore leading YAML front matter delimited by standalone triple dashes. Split at top-level headings, preserving their hierarchy. A heading inside a code fence stays in the body.
2. Limit each body to 1,000 characters. Prefer a paragraph boundary in the second half. Otherwise cut near a space or at the limit, repeating up to 120 characters. Long tables and code examples can span passages. The heading is extra.
3. Send headings and bodies in batches of up to 16 per file to BGE-M3 with truncation disabled. Reject missing, zero, non-finite or wrong-sized vectors. Store 1,024 components per chunk alongside its text and ordinal.
4. Reuse files when the SHA-256, model digest and chunking version match. Prepare changes before the write transaction. An unavailable selected file or failed embedding leaves the previous index in place.

### Selected Obsidian notes

Create `.local/obsidian.json` locally using an absolute vault directory and explicit relative Markdown paths with forward slashes. Example with synthetic paths:

```json
{
  "vault": "C:/Example/Vault",
  "notes": ["Engineering/Setup.md"]
}
```

Run `python -m uv run --locked python -m docmind obsidian`. The CLI reads only the listed files and prints aggregate counts. Links inside text are never followed. Review selected bodies first, including code and comments. Relative paths, text and vectors persist in the local Docker database. Keep credentials and personal data out of the selection.

Removing a path from a nonempty list and successfully syncing removes its database copy. Missing or empty selections abort. To remove **all** indexed Obsidian copies, use `python -m uv run --locked python -m docmind purge-obsidian --confirm`. This leaves source notes, configuration, sample guides and backups untouched. Running the Obsidian command again reimports the configured notes.
