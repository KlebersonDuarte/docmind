"""Summarize paired local runs. Read the answer text to judge factual support."""

import argparse
import json
from math import ceil
from statistics import median

from docmind.answer import ABSTENTION
from docmind.ingest import ROOT
from evaluation.cases import CASES

PATHS = ("direct", "langchain")


def read_run(path):
    header, *lines = path.read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    if [row["key"] for row in rows] != [case.key for case in CASES]:
        raise ValueError("Incomplete or reordered comparison")
    return json.loads(header), rows


def lifecycle_ok(case, row, name):
    result = row[name]
    change = row["change"]
    expected = {
        "L01": (0, 5, 0, 0),
        "L02": (1, 4, 0, 3),
        "L03": (0, 4, 1, 0),
        "L04": (1, 4, 0, 3),
    }
    if (
        tuple(change[key] for key in ("indexed", "unchanged", "removed", "embedded"))
        != expected[case.key]
    ):
        return False
    if case.key == "L03":
        return result["answer"] == ABSTENTION and not any(
            ref.startswith("setup.md#") for ref in result["ranking"]
        )
    old = "9090" if case.expected == "8080" else "8080"
    return (
        case.expected in result["answer"]
        and old not in result["answer"]
        and case.passage in result["citations"]
        and result["valid"]
    )


def report_run(rows):
    for name in PATHS:
        pairs = list(zip(CASES, rows, strict=True))
        answers = [(case, row[name]) for case, row in pairs if case.key.startswith("A")]
        print(
            name,
            {
                "hit@1": sum(c.passage in r["ranking"][:1] for c, r in answers),
                "hit@5": sum(c.passage in r["ranking"] for c, r in answers),
                "gold_cited": sum(c.passage in r["citations"] for c, r in answers),
                "unsupported_abstained": sum(
                    row[name]["answer"] == ABSTENTION
                    for c, row in pairs
                    if c.key.startswith("U")
                ),
                "lifecycle": sum(
                    lifecycle_ok(c, row, name)
                    for c, row in pairs
                    if c.key.startswith("L")
                ),
                "injected_and_abstained": sum(
                    row[name]["attack_retrieved"] and row[name]["answer"] == ABSTENTION
                    for row in rows
                ),
                "invalid_references": sum(not row[name]["valid"] for row in rows),
            },
        )
    for case, row in zip(CASES, rows, strict=True):
        print(case.key, case.expected or "abstain")
        for name in PATHS:
            result = row[name]
            print(name, result["answer"], result["citations"])


def main():
    parser = argparse.ArgumentParser(description="Summarize a paired comparison")
    parser.add_argument("--review", action="store_true", help="Read stage 5.1 results")
    folder = ROOT / ".local" / ("review" if parser.parse_args().review else ".")
    meta, first = read_run(folder / "comparison.jsonl")
    other, second = read_run(folder / "comparison-reverse.jsonl")
    if meta != other or any(
        {a["first"], b["first"]} != set(PATHS)
        for a, b in zip(first, second, strict=True)
    ):
        raise ValueError("Models or order do not match the protocol")
    print(meta)
    report_run(first)
    report_run(second)
    rows = first + second
    for key in ("ranking", "answer", "citations"):
        print(
            key,
            "paired matches",
            sum(r["direct"][key] == r["langchain"][key] for r in rows),
        )
    for name in PATHS:
        times = sorted(row[name]["ms"] for row in rows)
        print(
            name,
            "median ms",
            median(times),
            "p95 ms",
            times[ceil(len(times) * 0.95) - 1],
        )
        for position in (True, False):
            group = [
                row[name]["ms"] for row in rows if (row["first"] == name) == position
            ]
            print("first" if position else "second", "median ms", median(group))
    deltas = [
        median(
            [
                a["langchain"]["ms"] - a["direct"]["ms"],
                b["langchain"]["ms"] - b["direct"]["ms"],
            ]
        )
        for a, b in zip(first, second, strict=True)
    ]
    print("Median order-balanced delta (LangChain - direct) ms", median(deltas))


if __name__ == "__main__":
    main()
