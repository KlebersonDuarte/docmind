import pytest

from docmind.chunking import MAX_CHARS, OVERLAP, Chunk, chunk_markdown
from docmind.ingest import sample_files


def test_five_guides_have_three_passages_each():
    files = sample_files()
    assert len(files) == 5
    for path in files.values():
        chunks = chunk_markdown(path.read_text(encoding="utf-8"))
        assert len(chunks) == 3
        assert all(" > " in chunk.heading for chunk in chunks)


def test_metadata_fences_and_heading_hierarchy():
    text = """---
tags: [local]
---
# Serviço
## API
```sh
# comment
```
### Erros
Ver [[Guia]].
## Acesso
Use o painel."""
    parts = chunk_markdown(text)
    assert parts == [
        Chunk("Serviço > API", "```sh\n# comment\n```"),
        Chunk("Serviço > API > Erros", "Ver [[Guia]]."),
        Chunk("Serviço > Acesso", "Use o painel."),
    ]
    assert parts[1].embedding_input == "Serviço > API > Erros\n\nVer [[Guia]]."


def test_paragraph_break_and_long_word_overlap():
    paragraph = "x" * 600
    assert chunk_markdown(f"{paragraph}\n\n{paragraph}") == [Chunk("", paragraph)] * 2
    long_text = "a" * MAX_CHARS + "fim"
    first, second = chunk_markdown(long_text)
    assert first.content == long_text[:MAX_CHARS]
    assert second.content == long_text[MAX_CHARS - OVERLAP :]


@pytest.mark.parametrize("text", ["", "# Header", "---\nprivate: true"])
def test_invalid_or_empty_markdown(text):
    with pytest.raises(ValueError):
        chunk_markdown(text)
