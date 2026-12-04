"""Measure how well the assistant finds the right section, and how MIN_SCORE was chosen.

Usage:
    python evaluate.py           # results with the current settings
    python evaluate.py --scan    # also compare several thresholds

eval/questions.csv has one question per row and the section that should answer it,
or "none" when the lab documents don't cover the question.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

from assistant import answer as answer_settings
from assistant.answer import Assistant
from assistant.documents import load_documents
from assistant.retrieval import Retriever

ROOT = Path(__file__).resolve().parent


def load_questions() -> list[dict]:
    with (ROOT / "eval" / "questions.csv").open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


def evaluate(assistant: Assistant, questions: list[dict]) -> dict:
    covered = [q for q in questions if q["expected_section"] != "none"]
    uncovered = [q for q in questions if q["expected_section"] == "none"]
    result = {"covered": len(covered), "uncovered": len(uncovered),
              "top1": 0, "top3": 0, "answered": 0, "not_found": 0, "misses": []}
    for q in covered:
        ids = [hit.section.id for hit in assistant.retriever.search(q["question"], k=3)]
        result["top1"] += ids[0] == q["expected_section"]
        result["top3"] += q["expected_section"] in ids
        result["answered"] += assistant.ask(q["question"]).status == "answered"
        if ids[0] != q["expected_section"]:
            result["misses"].append((q["question"], q["expected_section"], ids[0]))
    for q in uncovered:
        result["not_found"] += assistant.ask(q["question"]).status == "not_found"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scan", action="store_true", help="compare several MIN_SCORE thresholds")
    args = parser.parse_args()

    sections = [s for doc in load_documents(ROOT / "lab_docs") for s in doc.sections]
    assistant = Assistant(Retriever(sections))
    questions = load_questions()

    r = evaluate(assistant, questions)
    pct = lambda n, d: f"{n}/{d} ({100 * n / d:.0f} %)"
    print(f"Questions: {r['covered']} covered by the documents, {r['uncovered']} not covered\n")
    print(f"Right section ranked first:          {pct(r['top1'], r['covered'])}")
    print(f"Right section in the top 3:          {pct(r['top3'], r['covered'])}")
    print(f"Covered questions answered:          {pct(r['answered'], r['covered'])}")
    print(f"Not-covered questions: 'not found':  {pct(r['not_found'], r['uncovered'])}")
    for question, expected, got in r["misses"]:
        print(f"  ranked first by mistake: {question!r} -> {got} (expected {expected})")

    if args.scan:
        print("\nMIN_SCORE  covered answered  not-covered 'not found'")
        original = answer_settings.MIN_SCORE
        for threshold in (0.10, 0.12, 0.14, 0.16, 0.18, 0.20):
            answer_settings.MIN_SCORE = threshold
            s = evaluate(assistant, questions)
            print(f"  {threshold:.2f}     {s['answered']:>2}/{s['covered']}             {s['not_found']}/{s['uncovered']}")
        answer_settings.MIN_SCORE = original


if __name__ == "__main__":
    main()
