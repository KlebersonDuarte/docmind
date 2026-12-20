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
