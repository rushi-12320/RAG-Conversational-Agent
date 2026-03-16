"""
rag/chat.py
-----------
Interactive multi-turn chat session.
"""

from __future__ import annotations

import sys
from typing import List, Dict

from .pipeline import RAGPipeline
from .llm import LLMBackend


class ChatSession:
    def __init__(self, pipeline: RAGPipeline, llm: LLMBackend, debug: bool = False):
        self.pipeline = pipeline
        self.llm = llm
        self.debug = debug
        self.history: List[Dict[str, str]] = []

    def answer(self, question: str) -> str:
        """Get an answer to a question (non-interactive mode)."""
        try:
            answer, chunks, scores = self.pipeline.answer(
                question=question,
                history=self.history,
                llm=self.llm,
                debug=self.debug,
            )
            # Update history for multi-turn support
            self.history.append({"role": "user", "content": question})
            self.history.append({"role": "assistant", "content": answer})
            if len(self.history) > 20:
                self.history = self.history[-20:]
            return answer
        except Exception as e:
            return f"[ERROR] {e}"

    def run(self) -> None:
        print("Type your question below. Commands: 'exit'/'quit' to stop, 'clear' to reset history.\n")

        while True:
            try:
                question = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n[Session ended]")
                break

            if not question:
                continue

            if question.lower() in {"exit", "quit", "q"}:
                print("[Session ended]")
                break

            if question.lower() == "clear":
                self.history.clear()
                print("[Conversation history cleared]\n")
                continue

            if question.lower() == "history":
                if not self.history:
                    print("[No history yet]\n")
                else:
                    for m in self.history:
                        role = "You" if m["role"] == "user" else "Agent"
                        print(f"  {role}: {m['content'][:200]}")
                    print()
                continue

            # ── Generate answer ───────────────────────────────────────────────
            print("\nAgent: [thinking…]", end="\r", flush=True)

            try:
                answer, chunks, scores = self.pipeline.answer(
                    question=question,
                    history=self.history,
                    llm=self.llm,
                    debug=self.debug,
                )
            except Exception as e:
                print(f"\nAgent: [ERROR] {e}\n")
                continue

            # Clear "thinking" line
            print(" " * 40, end="\r")
            print(f"Agent: {answer}\n")

            # Update history
            self.history.append({"role": "user", "content": question})
            self.history.append({"role": "assistant", "content": answer})

            # Keep history bounded to last 20 turns to stay within context window
            if len(self.history) > 20:
                self.history = self.history[-20:]
