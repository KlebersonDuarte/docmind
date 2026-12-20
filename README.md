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
