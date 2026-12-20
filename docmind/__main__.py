import argparse
from http.client import HTTPException

import psycopg

from docmind.chunking import chunk_markdown
from docmind.ingest import connect, ingest, sample_files


def main():
    parser = argparse.ArgumentParser(description="Index local Markdown documentation")
    parser.add_argument("command", choices=["preview", "ingest"])
    args = parser.parse_args()
    try:
        files = sample_files()
        if args.command == "preview":
            for name, path in files.items():
                for index, chunk in enumerate(
                    chunk_markdown(path.read_text(encoding="utf-8-sig"))
                ):
                    print(f"[{name}#{index}] {chunk.heading}\n{chunk.content}\n")
            return
        with connect() as db:
            stats = ingest(db, "sample", files)
        print("sample", " ".join(f"{key}={value}" for key, value in stats.items()))
    except psycopg.Error:
        parser.exit(1, "Database error. Check Docker and local credentials.\n")
    except (OSError, HTTPException, ValueError, RuntimeError, KeyError, TypeError):
        parser.exit(
            1, "Indexing failed. Check Markdown inputs and local Ollama models.\n"
        )


if __name__ == "__main__":
    main()
