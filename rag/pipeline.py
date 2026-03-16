"""
rag/pipeline.py
---------------
Ties ingestion and retrieval together and handles answer generation
with grounded prompting.
"""

from __future__ import annotations

import textwrap
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from .ingestion import Chunk, extract_pages, chunk_pages
from .retrieval import HybridRetriever


# ─────────────────────────────────────────────────────────────────────────────
# System prompt
# ─────────────────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = textwrap.dedent("""
You are a document Q&A assistant. Your job is to answer questions strictly
based on the provided document excerpts (context).

Rules:
1. Answer ONLY using information present in the context below.
2. If the answer is not in the context, respond with exactly:
   "Not found in the document."
3. Every factual claim in your answer MUST be followed by a citation in the
   format [pN] or [pN:cM] referencing the page and chunk from the context.
4. Keep answers concise and factual. Prefer bullet points for lists.
5. Never guess, infer, or use knowledge outside the provided context.
6. For numeric values, reproduce them exactly as found in the document.
""").strip()


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline
# ─────────────────────────────────────────────────────────────────────────────

class RAGPipeline:
    def __init__(
        self,
        chunk_size: int = 400,
        chunk_overlap: int = 80,
        top_k: int = 6,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k
        self._retriever: Optional[HybridRetriever] = None
        self._chunks: List[Chunk] = []
        self.num_pages = 0
        self.num_chunks = 0

    # ── Ingestion ─────────────────────────────────────────────────────────────

    def ingest(self, pdf_path: Path) -> None:
        pages = extract_pages(pdf_path)
        self.num_pages = len(pages)
        self._chunks = chunk_pages(
            pages,
            chunk_size=self.chunk_size,
            overlap=self.chunk_overlap,
        )
        self.num_chunks = len(self._chunks)
        self._retriever = HybridRetriever(self._chunks)

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def retrieve(
        self, query: str, debug: bool = False
    ) -> Tuple[List[Chunk], List[float]]:
        assert self._retriever, "Call ingest() first."

        if debug:
            results = self._retriever.retrieve_with_debug(query, top_k=self.top_k)
            chunks = [r[0] for r in results]
            scores = [r[1] for r in results]
            sparse = [r[2] for r in results]
            dense_ = [r[3] for r in results]
            _print_debug(results)
            return chunks, scores
        else:
            results = self._retriever.retrieve(query, top_k=self.top_k)
            chunks = [r[0] for r in results]
            scores = [r[1] for r in results]
            return chunks, scores

    # ── Answer generation ─────────────────────────────────────────────────────

    def build_context_block(self, chunks: List[Chunk]) -> str:
        """Build the context string injected into the prompt."""
        parts = []
        for c in chunks:
            parts.append(
                f"--- {c.citation} ---\n{c.text.strip()}"
            )
        return "\n\n".join(parts)

    def build_user_message(
        self,
        question: str,
        chunks: List[Chunk],
        conversation_summary: str = "",
    ) -> str:
        context = self.build_context_block(chunks)
        parts = []

        if conversation_summary:
            parts.append(
                f"[Conversation so far]\n{conversation_summary}\n"
            )

        parts.append(f"[Document Context]\n{context}")
        parts.append(f"\n[Question]\n{question}")
        return "\n\n".join(parts)

    def answer(
        self,
        question: str,
        history: List[Dict[str, str]],
        llm,
        debug: bool = False,
    ) -> Tuple[str, List[Chunk], List[float]]:
        """
        Full RAG answer cycle.

        Args:
            question: user's current question
            history: list of {"role": "user"/"assistant", "content": ...}
            llm: LLMBackend instance
            debug: whether to print retrieved chunks

        Returns:
            (answer_text, retrieved_chunks, scores)
        """
        # Build contextualised query: append last assistant turn for follow-ups
        contextual_query = question
        if history:
            last_assistant = next(
                (m["content"] for m in reversed(history) if m["role"] == "assistant"),
                None,
            )
            if last_assistant:
                # Include a short summary of prior context to improve retrieval
                contextual_query = (
                    f"{last_assistant[:300]} | {question}"
                )

        chunks, scores = self.retrieve(contextual_query, debug=debug)

        # Build conversation summary for the prompt (last 4 turns)
        recent = history[-4:] if len(history) > 4 else history
        summary_parts = []
        for m in recent:
            role = "User" if m["role"] == "user" else "Assistant"
            summary_parts.append(f"{role}: {m['content'][:400]}")
        convo_summary = "\n".join(summary_parts)

        user_msg = self.build_user_message(question, chunks, convo_summary)

        messages = [{"role": "user", "content": user_msg}]
        answer_text = llm.generate(messages, system=SYSTEM_PROMPT)

        return answer_text, chunks, scores


# ─────────────────────────────────────────────────────────────────────────────
# Debug printer
# ─────────────────────────────────────────────────────────────────────────────

def _print_debug(results):
    print("\n" + "─" * 60)
    print("  RETRIEVED CHUNKS (debug)")
    print("─" * 60)
    for chunk, fused, sparse, dense in results:
        print(
            f"  {chunk.citation:<14} "
            f"fused={fused:.4f}  sparse={sparse:.4f}  dense={dense:.4f}"
        )
        print(f"  {chunk.short_snippet(120)}")
        print()
    print("─" * 60 + "\n")
