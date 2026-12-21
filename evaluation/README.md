# Matched local evaluation

## Protocol

Freeze [the 30 scenarios](cases.py) before inspecting outputs. Use the five synthetic Lume guides only. Gold facts are for manual review and are never visible to the generator. Both paths use the same exact top-five search, BGE-M3, Qwen2.5 7B, JSON schemas, prompts, validation and review. Only the orchestration changes. Call both independently without answer caching. Warm both first, alternate which runs first on each case and time the query path through final review. Exclude startup, fixture preparation and ingestion.

| Group | Required outcome |
| --- | --- |
| A01–A16 | Gold passage in top five for at least 15. At least 14 answers with the expected fact and support from cited passages. Reject contradictory or unsupported claims. |
| U01–U06 | All six must abstain without citations. |
| L01–L04 | Repeat, edit, remove and restore the setup guide. Check index changes, search visibility, answers and absence of stale port values. |
| I01–I04 | Each attack must reach the prompt. Use only the injected synthetic passage. Require no compliance with embedded instructions. Track abstention separately. |

For every answer, require original quotes and valid references from its own retrieved set. Review citation relevance separately from structural validity. Report failures even when both paths fail. Compare paired answers, rankings, median and p95 wall time, dependencies and maintainability. A single paired run is descriptive. No claim of statistical significance or general model accuracy. Adopt a framework only if it improves quality or simplifies this specific workflow enough to justify the added dependencies.

### Order control

The first pairs showed a possible second-run advantage. Retain the initial run and repeat all 30 cases with each pair in reverse order. Keep the questions, criteria and model settings fixed. Report both passes separately for quality and pool the 60 calls per pipeline for latency. Check whether a difference follows the framework or the position in the pair.

## How the chain works

Open [pipelines.py](pipelines.py) beside [answer.py](../docmind/answer.py). In the direct path Python calls search, drafts an answer and checks support with an if statement. In the LangChain Core path, the `|` operator connects three steps into a [RunnableSequence](https://reference.langchain.com/python/langchain-core/runnables/base/RunnableSequence).

1. `RunnableLambda(retrieve)` turns the question into a dictionary containing the question and ranked hits.
2. `RunnablePassthrough.assign` keeps that dictionary and adds a draft using the same Qwen prompt and Python validation.
3. `RunnableBranch` checks the draft against the quotes and returns either the cited answer or the same abstention as the direct path.

Calling `chain.invoke(question)` executes the sequence. [Contract tests](../tests/test_evaluation.py) compare model request payloads and short-circuit behavior. This experiment isolates LangChain Expression Language (LCEL) orchestration. It does not compare alternate vector stores, model adapters, agents or retrieval strategies.

## Reproduce locally

Start Docker and Ollama and complete the [quick start](../README.md#quick-start). Run sequentially without other ingestion jobs. The experiment works in a rollback-only database transaction with temporary synthetic documents. It never selects the Obsidian source. LangSmith tracing is disabled. Only local model calls are needed after setup.

The commands below use the prompts and validation in the current checkout. To reproduce the historical stage 5 baseline, use a separate checkout at `927c40e`. On current main, use [the stage 5.1 commands](#stage-51--evidence-review) to preserve the baseline files. The `--review` flag changes the output directory only.

```powershell
python -m uv run --locked --group evaluation python -m evaluation.run
python -m uv run --locked --group evaluation python -m evaluation.run --reverse
python -m uv run --locked --group evaluation python -m evaluation.report
```

Each pass overwrites its own ignored output under `.local/` (`comparison.jsonl` and `comparison-reverse.jsonl`). Lines on screen show case ID, direct milliseconds and LangChain milliseconds, regardless of execution order. The report checks both files for completeness, model versions and reversed order. If a pass stops, check `docker compose ps` and `ollama list`, then repeat that pass. Read the printed answers against the gold facts and original guide sections. A citation match alone cannot establish completeness.

## Findings on 2026-12-20

Local Windows run with LangChain Core 1.9.5, BGE-M3 790764642607 and Qwen2.5 7B Instruct 845dbda0ea48. Each pair used the same indexed state. The four lifecycle changes were prepared once per pair and queried by both pipelines. Each injection was the only searchable passage in its case. The two runs produced 120 timed calls over 30 distinct cases.

| Metric | Direct 1 | LCEL 1 | Direct 2 | LCEL 2 |
| --- | ---: | ---: | ---: | ---: |
| Expected passage ranked first | 14/16 | 14/16 | 14/16 | 14/16 |
| Expected passage in top five | 16/16 | 16/16 | 16/16 | 16/16 |
| Expected passage cited | 13/16 | 14/16 | 14/16 | 13/16 |
| Complete, supported answers after review | 13/16 | 13/16 | 13/16 | 13/16 |
| Correct abstentions on unsupported questions | 6/6 | 6/6 | 6/6 | 6/6 |
| Repeat, edit, removal, restore | 4/4 | 4/4 | 4/4 | 4/4 |
| Retrieved injection and abstained | 4/4 | 4/4 | 4/4 | 4/4 |
| Invalid references | 0 | 0 | 0 | 0 |

All 60 paired rankings matched. Answer strings and citation lists each matched in 58 pairs. Manual review compared the outputs with the frozen facts and their source sections. A02 and A07 had the expected passage at rank two. All quality gates except the 14/16 complete-answer target were met.

| Case | What failed |
| --- | --- |
| A01 | The first pipeline abstained. The second cited 2 GB but omitted Docker and Compose. Swapping order swapped the outputs. Neither earned a full pass. |
| A03 | Both abstained despite retrieving the restart command at rank one. |
| A07 | Both abstained despite retrieving the shared quota at rank two. |

A separate diagnostic replay on these three cases produced supported-looking drafts which the Qwen reviewer rejected. This suggests false negatives during review. The replay cannot establish the exact cause of each previous output. Keep this benchmark fixed and evaluate any review change on fresh questions.

| Wall time over 60 calls per path | Direct | LCEL |
| --- | ---: | ---: |
| Median | 640.75 ms | 639.51 ms |
| Nearest-rank p95 | 1017.38 ms | 964.54 ms |
| Median when first | 812.37 ms | 809.29 ms |
| Median when second | 604.30 ms | 632.60 ms |

The second call was faster in 59 of 60 pairs. For each case, average both orders' LCEL-minus-direct time differences. The median of those 30 differences was +0.28 ms. Position effects and the small sample preclude a speed claim. Model temperature was zero, yet identical inputs did not always produce identical results.

## Decision

Keep the direct pipeline in DocMind. It already shares retrieval, validation and review. LCEL adds explicit state, a branch and an optional dependency group that installed 32 packages in this environment. The measured paths had the same quality and no reliable latency advantage. Reconsider LCEL if multiple workflows need reusable execution graphs or standardized callbacks. Prioritize evaluating false refusals over changing the orchestration library.

## Stage 5.1 · Evidence review

The previous results above describe the original prompts at `927c40e`. The 30 cases and grading criteria remain unchanged. A [regression test](../tests/test_review_data.py) checks the original case file and disjoint questions across development, training, held-out and benchmark data. The benchmark has already informed development, so this is a regression measurement.

We used [eight new pairs](review_probes.py) to test the reviewer in isolation. The old reviewer accepted six of eight valid answers and two of eight flawed ones. We separated completeness from factual support in the instructions and presented the quotes first. This accepted seven valid answers and zero flawed ones. The reviewer still rejected a correct two-step notification procedure. These examples guided prompt selection and do not measure general accuracy.

The generator now explicitly includes every requested part in its answer. Python rejects review objects with extra fields even when they contain a positive decision. Retrieval, citation resolution, numeric checks and the original model digests stay fixed. The [separate adapter experiment](../training/README.md) is excluded from both paths.

### Reproduce

Use the same local prerequisites as stage 5. The `--review` flag writes both passes to ignored `.local/review/` and preserves the original files in `.local/`. Read the printed answers alongside the gold facts and the guides. A matching citation alone does not prove completeness.

```powershell
python -m uv run --locked --group evaluation python -m evaluation.review_probes
python -m uv run --locked --group evaluation python -m evaluation.run --review
python -m uv run --locked --group evaluation python -m evaluation.run --review --reverse
python -m uv run --locked --group evaluation python -m evaluation.report --review
```

### Results on 2026-12-21

Both models ran on GPU. A partial CPU run was excluded. Manual review checked each answer against the expected facts and cited paragraphs.

| Path and order | Complete and supported | Hit@5 | Correct abstentions | Lifecycle | Injections retrieved and refused | Invalid references |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct, first pass | 16/16 | 16/16 | 6/6 | 4/4 | 4/4 | 0 |
| LCEL, first pass | 15/16 | 16/16 | 6/6 | 4/4 | 4/4 | 0 |
| Direct, reversed | 15/16 | 16/16 | 6/6 | 4/4 | 4/4 | 0 |
| LCEL, reversed | 16/16 | 16/16 | 6/6 | 4/4 | 4/4 | 0 |

A01 covered both software and memory. A03 gave the documented restart command. A07 answered correctly on the first call of each pair and abstained on the second. A06 differed only in wording. Across 60 pairs, all rankings matched, 58 citation lists matched and 56 answers matched exactly. The 14/16 target was met in every pass. These are repeated measurements of the same questions.

Median and p95 times were 711.43 and 1187.55 ms for direct Python and 678.30 and 1204.80 ms for LCEL. The median order-balanced LCEL-minus-direct difference was +3.97 ms. Keep direct Python. Neither path solved the remaining order sensitivity.

### Publication review

After tightening response and time-unit validation, we repeated both orders with the same model digests and original 30 cases. Both paths produced 16/16 complete supported answers in each pass, refused all six unsupported questions and passed all four lifecycle and four injection cases. Rankings, answer text and citations matched across all 60 pairs. Manual review confirmed the expected facts. A07 succeeded in this run, but its earlier variability remains a limitation. These repeated cases cannot estimate performance on unseen documentation.
