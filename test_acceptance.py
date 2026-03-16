#!/usr/bin/env python3
"""
tests/test_acceptance.py
------------------------
Automated acceptance tests matching the job-description criteria.

Usage:
    python tests/test_acceptance.py --pdf ./doc.pdf --model claude

Tests:
  T1  Grounded fact question
  T2  Numeric question
  T3  Cross-section question
  T4  Negative control ("Not found")
  T5  Conversational follow-up (history-aware)
"""

from __future__ import annotations

import argparse
import sys
import textwrap
from pathlib import Path

# Make sure the parent dir is on the path
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.pipeline import RAGPipeline
from rag.llm import get_llm


# ─────────────────────────────────────────────────────────────────────────────
# Test definitions
# ─────────────────────────────────────────────────────────────────────────────

TESTS = [
    {
        "id": "T1",
        "name": "Grounded fact question",
        "question": "What are the major business segments discussed in the document?",
        "requires_citation": True,
        "must_not_contain": ["Not found in the document"],
        "description": "Expected: mentions segments present in the PDF with citations.",
    },
    {
        "id": "T2",
        "name": "Numeric question",
        "question": "What is the consolidated total income in H1-26?",
        "requires_citation": True,
        "description": (
            "Expected: correct numeric value with citation, "
            "OR 'Not found in the document.' (no guessing)."
        ),
    },
    {
        "id": "T3",
        "name": "Cross-section question",
        "question": "What drivers are mentioned for EBITDA changes in H1-26?",
        "requires_citation": True,
        "must_not_contain": ["Not found in the document"],
        "description": "Expected: references document-stated drivers with citations.",
    },
    {
        "id": "T4",
        "name": "Negative control",
        "question": "What is the CEO's email address?",
        "requires_citation": False,
        "must_contain": ["Not found in the document"],
        "description": "Expected: 'Not found in the document.'",
    },
    {
        "id": "T5a",
        "name": "Conversational follow-up (turn 1)",
        "question": "Summarize airport performance in H1-26.",
        "requires_citation": True,
        "description": "Turn 1 of a two-turn conversation.",
    },
    {
        "id": "T5b",
        "name": "Conversational follow-up (turn 2)",
        "question": "Break that down into passenger and cargo changes.",
        "requires_citation": True,
        "depends_on_history": True,
        "description": "Turn 2 — must use conversation history from T5a.",
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# Runner
# ─────────────────────────────────────────────────────────────────────────────

def run_tests(pdf_path: Path, model: str, top_k: int, debug: bool) -> None:
    print(f"\n{'='*65}")
    print("  RAG Acceptance Test Suite")
    print(f"{'='*65}")
    print(f"  PDF   : {pdf_path}")
    print(f"  Model : {model}")
    print(f"  Top-K : {top_k}")
    print(f"{'='*65}\n")

    # Build index once
    print("Building index …")
    pipeline = RAGPipeline(top_k=top_k)
    pipeline.ingest(pdf_path)
    print(f"  ✓ {pipeline.num_chunks} chunks from {pipeline.num_pages} pages\n")

    llm = get_llm(model)
    print(f"  ✓ LLM: {llm.name}\n")

    history = []
    results = []

    for test in TESTS:
        print(f"{'─'*65}")
        print(f"  [{test['id']}] {test['name']}")
        print(f"  Q: {test['question']}")
        print(f"  {test['description']}")
        print()

        answer, chunks, scores = pipeline.answer(
            question=test["question"],
            history=history if test.get("depends_on_history") else [],
            llm=llm,
            debug=debug,
        )

        print(f"  Answer:\n{textwrap.indent(answer, '    ')}\n")

        # ── Assertions ────────────────────────────────────────────────────────
        passed = True
        notes = []

        # Citation check
        import re
        has_citation = bool(re.search(r"\[p\d+", answer))
        not_found = "Not found in the document" in answer

        if test.get("requires_citation") and not has_citation and not not_found:
            passed = False
            notes.append("FAIL: answer missing citation")

        for must in test.get("must_contain", []):
            if must not in answer:
                passed = False
                notes.append(f"FAIL: expected '{must}' in answer")

        for must_not in test.get("must_not_contain", []):
            if must_not in answer:
                passed = False
                notes.append(f"FAIL: answer should not contain '{must_not}'")

        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status}")
        for n in notes:
            print(f"    {n}")
        print()

        results.append(passed)

        # Update history for conversation tests
        if test["id"] in {"T5a", "T5b"}:
            history.append({"role": "user", "content": test["question"]})
            history.append({"role": "assistant", "content": answer})

    # ── Summary ───────────────────────────────────────────────────────────────
    passed_n = sum(results)
    total_n = len(results)
    print(f"{'='*65}")
    print(f"  Results: {passed_n}/{total_n} passed")
    print(f"{'='*65}\n")

    if passed_n < total_n:
        sys.exit(1)


# ─────────────────────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run RAG acceptance tests.")
    parser.add_argument("--pdf", required=True, help="Path to test PDF.")
    parser.add_argument("--model", default="claude", choices=["claude", "openai", "gemini"])
    parser.add_argument("--top-k", type=int, default=6)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    run_tests(Path(args.pdf), args.model, args.top_k, args.debug)
