import hashlib
from pathlib import Path

from evaluation.cases import CASES
from evaluation.review_probes import PROBES
from training.examples import HOLDOUT, TRAIN, examples


def test_review_examples_are_balanced_and_separate():
    reserved = {case.question for case in CASES}
    probes = {question for question, *_ in PROBES}
    assert len(probes) == 8
    assert probes.isdisjoint(reserved)
    reserved.update(probes)
    for pairs, size in ((TRAIN, 20), (HOLDOUT, 12)):
        questions = {pair.question for pair in pairs}
        assert len(questions) == size
        assert questions.isdisjoint(reserved)
        reserved.update(questions)
        rows = list(examples(pairs))
        assert len(rows) == 2 * size
        assert sum(label for _, label in rows) == size
        for pair in pairs:
            assert pair.quote and pair.accepted != pair.rejected


def test_golden_cases_stay_frozen():
    path = Path(__file__).resolve().parents[1] / "evaluation/cases.py"
    digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert digest == "4ed1967f6dead7ac2fdb3af0c82f88e1f5a26a220e04e9f0b9e7360a62d69e91"
