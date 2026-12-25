# DocMind

DocMind answers questions about Markdown documentation in Brazilian Portuguese. It retrieves relevant passages with BGE-M3 and pgvector, then asks Qwen2.5 7B Instruct to draft and check a cited answer. Both models run locally through Ollama.

| Question about the fictional Lume API | Expected behavior |
| --- | --- |
| Quantas chamadas posso fazer por minuto? | Answer 60 per client and cite [the quota section](guides/api-limits.md#requisições-por-minuto). |
| Qual é o limite diário de chamadas? | Abstain without citations. The guide only specifies a per-minute limit. |

## Quick start

From the repository root, use Python 3.12–3.14 with uv installed, Docker Compose v2 and a running Ollama server. The first setup downloads about 6 GB of models. The demo uses five synthetic guides and needs no personal files, cloud account or API key.

```powershell
python -m uv sync --locked
python scripts/setup_secrets.py
docker compose up -d --wait
ollama pull bge-m3
ollama pull qwen2.5:7b-instruct
python -m uv run --locked python -m docmind ingest
python -m uv run --locked python -m docmind ask "Quantas chamadas posso fazer por minuto?"
```

For a browser demo, follow the [Swagger UI walkthrough](#stage-6--local-api-and-swagger-ui). The HTTP service is unauthenticated and intended for one trusted computer. Keep it on loopback. [Obsidian](#selected-obsidian-notes) is opt-in. Keep notes, local settings, logs and model files out of commits, issue reports and screenshots.

## Implementation guide

1. Verify PostgreSQL with pgvector and both local Ollama models.
2. Index Markdown sections and handle document changes.
3. Inspect exact cosine retrieval independently of generation.
4. Generate answers and validate citations.
5. Evaluate 30 cases and compare direct orchestration with LangChain.
6. [Ask through local FastAPI and Swagger UI](#stage-6--local-api-and-swagger-ui).

## Stage 1 · Local infrastructure

Use the [quick start](#quick-start) above. If Ollama is offline, run `ollama serve` in another terminal on its default loopback address. PostgreSQL listens on loopback port 55432. The first start of an empty volume applies [the schema](db/init.sql). Keep the generated files in `.local/` with that volume. The setup script preserves existing credentials. Regenerating them will not change passwords inside an initialized database.

### Verify

```powershell
python -m uv run --locked ruff check .
python -m uv run --locked ruff format --check .
$env:DOCMIND_TEST_OLLAMA = "1"
python -m uv run --locked --group evaluation python -m pytest -q -rs
```

Tests cover the database, Markdown splitting, model validation, rollback, vault selection, ranking, cited answers and the HTTP contract. Database tests run inside transactions that roll back. Six opt-in checks exercise real local embeddings, cosine search, generation, evidence updates, abstention, untrusted content and an API request after rebuilding the sample index. CI runs deterministic tests without downloading models. Windows may skip the symlink test when link creation is restricted.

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

## Stage 3 · Semantic search

Run after indexing. Search returns passages from one source at a time. It uses local BGE-M3 and PostgreSQL without calling the answer generator.

```powershell
python -m uv run --locked python -m docmind search "Quantas chamadas posso fazer por minuto?" --top-k 3
python -m uv run --locked python -m docmind search "Qual é o limite diário de chamadas?" --top-k 1
python -m uv run --locked python -m docmind search "Qual é a previsão do tempo para amanhã?" --min-score 0.5
python -m uv run --locked python -m docmind search --source obsidian
```

Omit the question to enter it interactively and keep it out of shell history. The terminal displays matching text and relative paths, so avoid sharing private output. The default source is `sample`. Obsidian requires a current selection and its own sync.

### Read the ranking

The query becomes a 1,024-dimensional vector. For each eligible passage, cosine similarity is the dot product divided by both vector lengths. For example, vectors (1, 0) and (3, 4) have a dot product of 3 and lengths 1 and 5. Similarity is 3 / 5 = 0.6. The pgvector operator `<=>` returns cosine distance, 1 − 0.6 = 0.4. Sorting by increasing distance puts the closest directions first. Equal distances use file path and chunk number.

| Trial with the sample guides | First passage | Similarity | Interpretation |
| --- | --- | ---: | --- |
| Calls per minute | api-limits.md#0 | 0.7177 | The passage explicitly states 60 requests per minute. |
| Daily limit | api-limits.md#0 | 0.6183 | Same topic, wrong time unit. No daily quota is documented. |
| Weather forecast | authentication.md#1 | 0.3611 | An unrelated nearest neighbor. The example cutoff hides it. |

Scores can vary with model and corpus versions. They measure direction, not the probability of a correct answer. `--top-k` accepts 1 to 20 and defaults to 5. `--min-score` accepts −1 to 1 and defaults to −1 to show the raw ranking. The example threshold is illustrative. Evaluate a cutoff on separate examples before using it to drive abstention.

### Index checks

Search rereads the selected files to verify checksums. Only active, currently selected paths from the requested source participate. If content, model digest or chunking version differs, sync that source again using `ingest` or `obsidian`. New files need indexing before they can appear. Empty results can mean an empty selection in the index or a restrictive minimum score. See [search.py](docmind/search.py) and [ranking tests](tests/test_search.py).

## Stage 4 · Cited answers

Run the same question through search and generation to inspect the evidence before seeing the answer. Start Docker and Ollama and complete the sample sync first.

```powershell
python -m uv run --locked python -m docmind search "Quantas chamadas posso fazer por minuto?" --top-k 2
python -m uv run --locked python -m docmind ask "Quantas chamadas posso fazer por minuto?"
python -m uv run --locked python -m docmind ask "Qual é o limite diário de chamadas?"
python -m uv run --locked python -m docmind ask --source obsidian
```

Expect a Portuguese answer citing the per-client quota in `sample/api-limits.md#0`. The daily question should produce an insufficient-evidence message without citations. The final command prompts for a question about previously selected notes. Files and quotes appear in the terminal. Omit sensitive questions from shell history and keep the output private.

### How the evidence reaches the answer

1. BGE-M3 embeds the question. The same exact search retrieves up to five chunks from one source, with no minimum score. A similar passage can still have the wrong unit.
2. DocMind numbers the paragraphs within those results. It sends the question, excerpt IDs, headings and text to local Qwen2.5 7B Instruct. The model has no tools. A structured draft contains a short PT-BR answer and up to three IDs, or empty fields.
3. Python checks the IDs, resolves the original paragraphs and rejects uncited numeric values and common time periods missing from the evidence. The file, zero-based chunk number, heading and quote come from retrieval. The model cannot choose a different file by inventing a path.
4. A separate request asks the same Qwen model to check the entire question and draft against the selected quotes. Only explicit approval releases the answer. Missing evidence, rejected drafts or a negative review produce abstention. Connection errors and malformed or truncated model responses are reported separately.

### Limits and reproducibility

The second pass adds latency and can repeat the first pass's mistakes. Number and time checks are heuristics. They do not prove that a number describes the correct entity or that a source is accurate. A passage may contain misleading instructions. Inspect the quotes and never execute commands just because they appear in a result.

The [live tests](tests/test_ollama.py) replace 60 with 42 in a temporary guide, sync the changed file, and verify the new answer and citation. The transaction rolls back and the original guide stays untouched. No training or model update occurs. [Deterministic tests](tests/test_answer.py) cover fabricated IDs, unsupported numbers, wrong time periods, empty results and model failures. See [answer.py](docmind/answer.py) for both prompts.

## Stage 5 · LangChain comparison

Keep direct Python for the application. Two order-balanced runs over the same 30 synthetic cases found no quality improvement from changing orchestration. Both paths retrieved the expected passage in all 16 answerable cases and produced 13 complete supported answers, one short of the target. The [protocol and findings](evaluation/README.md) include reproduction commands, individual failure analysis and timing limits. LangChain Core is an optional evaluation dependency. The CLI and local models work without it.

## Stage 5.1 · Evidence review

The draft must cover every part of the question. The reviewer receives the evidence first and checks completeness and support separately. Only a single boolean approval field is accepted. On the [same 30 cases](evaluation/README.md#stage-51--evidence-review), each path produced 15 or 16 complete answers out of 16 per pass. The shared-quota question still triggered an occasional refusal. Unsupported questions and injected instructions were refused in both passes.

A [separate QLoRA experiment](training/README.md) trained the Qwen reviewer on 40 synthetic examples. It scored 21/24 on held-out decisions both before and after training. The CLI continues to use the original Ollama weights.

## Stage 6 · Local API and Swagger UI

Start Docker and Ollama, then follow the stage 1 setup once. In the repository root, sync the guides and start the server in PowerShell.

```powershell
docker compose up -d --wait
python -m uv run --locked python -m docmind ingest
python -m uv run --locked python -m uvicorn docmind.api:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

Keep the terminal open. This is an unauthenticated, single-user service. Keep it on loopback. Other processes on the computer can query indexed sources while it runs. Press Ctrl+C in the server terminal to stop it.

### Try it in Swagger UI

1. Open [Swagger UI](http://127.0.0.1:8000/docs). Expand **POST /ask** and select **Try it out**.
2. Keep the example question and `sample` source. Select **Execute**. Under **Server response**, look for 60 calls per minute, `abstained: false` and a quote from `api-limits.md` at index 0.
3. Change the question to “Qual é o limite diário de chamadas?” and execute again. Expect HTTP 200 with `abstained: true` and an empty citation list.
4. Set the question to a single space. Expect HTTP 422 before retrieval.

FastAPI generates [OpenAPI](http://127.0.0.1:8000/openapi.json). The interactive page is Swagger UI, served locally with [fastapi-swagger](https://pypi.org/project/fastapi-swagger/). No external validator or CDN is required.

### Repeat with curl

Use PowerShell 7.3+ in another terminal with a version of curl that supports `--json`.

```powershell
curl.exe -sS --json '{"question":"Quantas chamadas posso fazer por minuto?"}' http://127.0.0.1:8000/ask
curl.exe -sS --json '{"question":"Qual é o limite diário de chamadas?"}' http://127.0.0.1:8000/ask
curl.exe -sS -i --json '{"question":" "}' http://127.0.0.1:8000/ask
```

### Contract

The [HTTP handler](docmind/api.py) calls the CLI's `ask()` function. Send JSON with a question of 1–1000 characters after trimming. The optional source is `sample` by default. Use `obsidian` only after [syncing selected notes](#selected-obsidian-notes). Both the relative filename and the cited text appear in the response. Keep private questions out of shell history and use the interactive CLI for sensitive work. Only the CLI manages files and indexing.

| HTTP status | Meaning |
| --- | --- |
| 200 | Cited answer or explicit abstention. Check `abstained` before reading `citations`. |
| 409 | Index mismatch. Sync the selected source in the CLI and retry. |
| 422 | Invalid question, source, JSON or extra field. |
| 502 | Invalid structured generation from Qwen. |
| 503 | Check the local database, Ollama, selected files and local settings. |

[API tests](tests/test_api.py) cover validation, safe errors, source selection, citations and local documentation. The [live suite](tests/test_ollama.py) rebuilds all 15 sample vectors and queries the HTTP interface inside a transaction that rolls back. Use the stage 1 verification commands. The API adds no database tables or model changes.

## License

The code is available under the [Apache License 2.0](LICENSE). You may use, change and share it, as long as you keep the license and the [credit to the author](NOTICE). The models that Ollama downloads, BGE-M3 and Qwen2.5, are not part of this repository and keep their own licenses.
