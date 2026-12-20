import argparse
from http.client import HTTPException

import psycopg

from docmind.chunking import chunk_markdown
from docmind.ingest import ROOT, connect, ingest, sample_files
from docmind.obsidian import purge_notes, selected_notes


def main():
    parser = argparse.ArgumentParser(description="Index local Markdown documentation")
    parser.add_argument(
        "command", choices=["preview", "ingest", "obsidian", "purge-obsidian"]
    )
    parser.add_argument(
        "--confirm", action="store_true", help="Confirm removal of indexed notes"
    )
    args = parser.parse_args()
    try:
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
    except psycopg.Error:
        parser.exit(1, "Database error. Check Docker and local credentials.\n")
    except (OSError, HTTPException, ValueError, RuntimeError, KeyError, TypeError):
        parser.exit(
            1, "Indexing failed. Check Markdown inputs and local Ollama models.\n"
        )


if __name__ == "__main__":
    main()
