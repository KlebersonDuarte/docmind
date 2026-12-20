from dataclasses import dataclass

from markdown_it import MarkdownIt

MAX_CHARS = 1000
OVERLAP = 120
PARSER = MarkdownIt()


@dataclass(frozen=True)
class Chunk:
    heading: str
    content: str

    @property
    def embedding_input(self) -> str:
        return f"{self.heading}\n\n{self.content}".strip()


def split_section(text: str):
    text = text.strip()
    while len(text) > MAX_CHARS:
        end = text.rfind("\n\n", MAX_CHARS // 2, MAX_CHARS + 1)
        if end >= 0:
            yield text[:end].rstrip()
            text = text[end:].lstrip()
            continue

        end = text.rfind(" ", MAX_CHARS // 2, MAX_CHARS + 1)
        if end < 0:
            end = MAX_CHARS
        yield text[:end].rstrip()
        text = text[end - OVERLAP :].lstrip()
    if text:
        yield text


def chunk_markdown(markdown: str) -> list[Chunk]:
    lines = markdown.splitlines()
    if lines and lines[0].strip() == "---":
        try:
            lines = lines[lines.index("---", 1) + 1 :]
        except ValueError as error:
            raise ValueError("Unclosed front matter") from error

    headings = {}
    chunks = []
    start = 0
    tokens = PARSER.parse("\n".join(lines))
    for i, token in enumerate(tokens):
        if token.type != "heading_open" or token.level != 0:
            continue
        end, next_start = token.map
        label = " > ".join(headings.values())
        chunks.extend(
            Chunk(label, part) for part in split_section("\n".join(lines[start:end]))
        )
        depth = int(token.tag[1])
        headings = {level: title for level, title in headings.items() if level < depth}
        headings[depth] = tokens[i + 1].content
        start = next_start
    label = " > ".join(headings.values())
    chunks.extend(
        Chunk(label, part) for part in split_section("\n".join(lines[start:]))
    )
    if not chunks:
        raise ValueError("Markdown has no body text")
    return chunks
