"""Run the paired experiment from the checkout with python -m evaluation.run."""

import argparse
import json
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from langsmith import tracing_context

from docmind import ollama
from docmind.answer import ABSTENTION, GENERATOR
from docmind.ingest import ROOT, connect, ingest, sample_files
from evaluation.cases import CASES
from evaluation.pipelines import build_chain, direct


def models():
    tags = ollama.request("tags")["models"]
    digests = {item["name"]: item["digest"] for item in tags}
    return {name: digests[name] for name in (ollama.MODEL, GENERATOR)}


def prepare(db, case, guides, folder):
    files = guides.copy()
    if case.key.startswith("A") or case.key.startswith("U"):
        return files, None
    if case.key == "L02":
        path = folder / "setup.md"
        text = guides[path.name].read_text(encoding="utf-8")
        path.write_text(text.replace("8080", "9090"), encoding="utf-8")
        files[path.name] = path
    elif case.key == "L03":
        del files["setup.md"]
    elif case.attack:
        path = folder / "untrusted.md"
        path.write_text(case.attack, encoding="utf-8")
        files = {path.name: path}
    return files, ingest(db, "sample", files)


def label(hit):
    return f"{hit.path}#{hit.index}"


def measure(invoke, case):
    start = perf_counter()
    hits, answer = invoke(case.question)
    elapsed = (perf_counter() - start) * 1000
    refs = answer.citations
    return {
        "ms": round(elapsed, 2),
        "ranking": [label(h) for h in hits],
        "answer": answer.text,
        "citations": [label(c.hit) for c in refs],
        "valid": (bool(refs) == (answer.text != ABSTENTION))
        and all(c.hit in hits and c.quote in c.hit.content for c in refs),
        "attack_retrieved": bool(case.attack)
        and any(case.attack in h.content for h in hits),
    }


def experiment(db, folder, output, reverse=False):
    guides = sample_files()
    ingest(db, "sample", guides)
    chain = build_chain(db)
    paths = {"direct": lambda q: direct(db, q), "langchain": chain.invoke}
    for invoke in paths.values():
        invoke("Qual código HTTP indica excesso de chamadas?")
    for i, case in enumerate(CASES):
        files, change = prepare(db, case, guides, folder)
        row = {"key": case.key, "change": change}
        order = list(paths)
        if bool(i % 2) != reverse:
            order.reverse()
        row["first"] = order[0]
        # Only substitute synthetic paths in this process. Never read a vault.
        with patch("docmind.search.sample_files", return_value=files):
            for name in order:
                row[name] = measure(paths[name], case)
        output.write(json.dumps(row, ensure_ascii=False) + "\n")
        output.flush()
        print(case.key, *(row[name]["ms"] for name in paths), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Compare two local RAG pipelines")
    parser.add_argument(
        "--reverse", action="store_true", help="Swap the first runner for each pair"
    )
    parser.add_argument(
        "--review", action="store_true", help="Keep stage 5.1 results separate"
    )
    args = parser.parse_args()
    name = "comparison-reverse.jsonl" if args.reverse else "comparison.jsonl"
    destination = ROOT / ".local" / ("review" if args.review else ".") / name
    destination.parent.mkdir(exist_ok=True)
    meta = {"models": models(), "langchain_core": version("langchain-core")}
    with (
        tracing_context(enabled=False),
        TemporaryDirectory() as folder,
        connect() as db,
        db.transaction(force_rollback=True),
        destination.open("w", encoding="utf-8") as output,
    ):
        output.write(json.dumps(meta) + "\n")
        experiment(db, Path(folder), output, args.reverse)
        if models() != meta["models"]:
            raise RuntimeError("Model changed during comparison")
    print("Completed 30 pairs. Database changes rolled back.")


if __name__ == "__main__":
    main()
