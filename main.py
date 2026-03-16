#!/usr/bin/env python3
"""
RAG Conversational Agent — main entry point.

Usage:
    python main.py --pdf ./doc.pdf
    python main.py --pdf ./doc.pdf --top-k 6 --debug
    python main.py --pdf ./doc.pdf --model claude   # or openai / gemini
"""

import argparse
import sys
from pathlib import Path

from rag.pipeline import RAGPipeline
from rag.chat import ChatSession


def main():
    parser = argparse.ArgumentParser(
        description="Conversational RAG agent grounded in a PDF document."
    )
    parser.add_argument("--pdf", required=True, help="Path to the PDF file to ingest.")
    parser.add_argument(
        "--top-k", type=int, default=6, help="Number of chunks to retrieve per query."
    )
    parser.add_argument(
        "--model",
        default="claude",
        choices=["claude", "openai", "gemini"],
        help="LLM backend to use for answer generation.",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Show retrieved chunks and scores for each question.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=400,
        help="Target words per chunk (default 400).",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=80,
        help="Word overlap between adjacent chunks (default 80).",
    )
    parser.add_argument(
        "--question",
        type=str,
        default=None,
        help="Ask a single question and exit (non-interactive mode).",
    )
    args = parser.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"[ERROR] PDF not found: {pdf_path}", file=sys.stderr)
        sys.exit(1)

    print(f"\n{'='*60}")
    print("  RAG Conversational Agent")
    print(f"{'='*60}")
    print(f"  PDF      : {pdf_path}")
    print(f"  Model    : {args.model}")
    print(f"  Top-K    : {args.top_k}")
    print(f"  Chunks   : size={args.chunk_size} words, overlap={args.chunk_overlap} words")
    print(f"  Debug    : {args.debug}")
    print(f"{'='*60}\n")

    # ── Build index ──────────────────────────────────────────────────────────
    print("[1/3] Extracting and chunking PDF …")
    pipeline = RAGPipeline(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        top_k=args.top_k,
    )
    pipeline.ingest(pdf_path)
    print(f"      ✓ {pipeline.num_chunks} chunks indexed from {pipeline.num_pages} pages\n")

    # ── Choose LLM ───────────────────────────────────────────────────────────
    print("[2/3] Initialising LLM backend …")
    from rag.llm import get_llm
    llm = get_llm(args.model)
    print(f"      ✓ Using: {llm.name}\n")

    # ── Start chat loop ───────────────────────────────────────────────────────
    print("[3/3] Chat session ready. Type 'exit' or 'quit' to stop.\n")
    session = ChatSession(pipeline=pipeline, llm=llm, debug=args.debug)
    
    # If a single question was provided, answer it and exit
    if args.question:
        print(f"You: {args.question}")
        response = session.answer(args.question)
        print(f"Assistant: {response}\n")
    else:
        # Otherwise start interactive chat loop
        session.run()


if __name__ == "__main__":
    main()
