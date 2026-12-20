import argparse
from http.client import HTTPException

import psycopg

from docmind.answer import Answer, GenerationError, ask
from docmind.chunking import chunk_markdown
from docmind.ingest import ROOT, connect, ingest, sample_files
from docmind.obsidian import purge_notes, selected_notes
from docmind.search import SearchError, search


def print_text(text: str):
    # Keep terminal control sequences in Markdown from affecting the display.
    print("".join(c for c in text if c.isprintable() or c in "\n\t"))


def print_answer(source: str, answer: Answer):
    print_text(answer.text)
    for number, citation in enumerate(answer.citations, 1):
        hit = citation.hit
        print_text(
            f"\n[{number}] {source}/{hit.path}#{hit.index} | {hit.heading}\n"
            f"“{citation.quote}”"
        )


def print_hits(source, hits):
    if not hits:
        print("No matching passages. Check the index and minimum score.")
    for rank, hit in enumerate(hits, 1):
        text = (
            f"{rank}. [{source}/{hit.path}#{hit.index}] {hit.heading}\n"
            f"similarity={hit.similarity:.6f} distance={hit.distance:.6f}\n"
            f"{hit.content}\n"
        )
        print_text(text)


def main():
    parser = argparse.ArgumentParser(
        description="Index, search and ask about local Markdown"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("preview", help="Inspect sample passages")
    commands.add_parser("ingest", help="Sync sample guides")
    commands.add_parser("obsidian", help="Sync selected notes")
    commands.add_parser("purge-obsidian").add_argument(
        "--confirm", action="store_true", help="Confirm removal of indexed notes"
    )
    ranked = commands.add_parser(
        "search", help="Rank local passages by cosine similarity"
    )
    cited = commands.add_parser("ask", help="Answer with local evidence or abstain")
    for query in (ranked, cited):
        query.add_argument(
            "question", nargs="?", help="Omit to enter a question interactively"
        )
        query.add_argument("--source", choices=["sample", "obsidian"], default="sample")
    ranked.add_argument("--top-k", type=int, default=5)
    ranked.add_argument("--min-score", type=float, default=-1.0)
    args = parser.parse_args()
    try:
        if args.command in ("ask", "search"):
            question = (
                args.question if args.question is not None else input("Question: ")
            )
            with connect() as db:
                if args.command == "ask":
                    print_answer(args.source, ask(db, question, args.source))
                else:
                    hits = search(db, question, args.source, args.top_k, args.min_score)
                    print_hits(args.source, hits)
            return
        if args.command == "purge-obsidian":
            if not args.confirm:
                parser.error("Use --confirm to remove all indexed Obsidian copies")
            with connect() as db:
                print(f"obsidian removed={purge_notes(db)}")
            return
        source = "obsidian" if args.command == "obsidian" else "sample"
        files = (
            selected_notes(ROOT / ".local/obsidian.json")
            if source == "obsidian"
            else sample_files()
        )
        if args.command == "preview":
            for name, path in files.items():
                for index, chunk in enumerate(
                    chunk_markdown(path.read_text(encoding="utf-8-sig"))
                ):
                    print(f"[{name}#{index}] {chunk.heading}\n{chunk.content}\n")
            return
        with connect() as db:
            stats = ingest(db, source, files)
        print(source, " ".join(f"{key}={value}" for key, value in stats.items()))
    except GenerationError:
        parser.exit(
            1, "Invalid model response. Check the local Qwen model and retry.\n"
        )
    except SearchError as error:
        parser.exit(1, f"{error}\n")
    except EOFError:
        parser.exit(1, "Missing question.\n")
    except psycopg.Error:
        parser.exit(1, "Database error. Check Docker and local credentials.\n")
    except (OSError, HTTPException, ValueError, RuntimeError, KeyError, TypeError):
        parser.exit(1, "Check selected Markdown files, local settings and Ollama.\n")


if __name__ == "__main__":
    main()
