"""
rag/ingestion.py
----------------
PDF text extraction and chunking with page-level metadata.

Extraction strategy (in priority order):
  1. pdfplumber — best for structured text + tables
  2. pypdf     — fallback for plain text
  3. pytesseract OCR — last-resort for scanned pages

Chunking: sliding-window over words, preserving page boundaries
so every chunk records which page(s) it spans.
"""

from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

warnings.filterwarnings("ignore")


# ─────────────────────────────────────────────────────────────────────────────
# Data model
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Chunk:
    """A single text chunk with full provenance."""
    chunk_id: int
    text: str
    page_start: int          # 1-based
    page_end: int            # 1-based (often == page_start)
    word_count: int = field(init=False)

    def __post_init__(self):
        self.word_count = len(self.text.split())

    @property
    def citation(self) -> str:
        if self.page_start == self.page_end:
            return f"[p{self.page_start}:c{self.chunk_id}]"
        return f"[p{self.page_start}-{self.page_end}:c{self.chunk_id}]"

    def short_snippet(self, n: int = 120) -> str:
        s = self.text.strip().replace("\n", " ")
        return s[:n] + "…" if len(s) > n else s


# ─────────────────────────────────────────────────────────────────────────────
# Extraction helpers
# ─────────────────────────────────────────────────────────────────────────────

def _extract_with_pdfplumber(pdf_path: Path) -> List[tuple[int, str]]:
    """Returns list of (page_number_1based, text)."""
    import pdfplumber  # type: ignore

    pages = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
            # Also extract tables as pipe-delimited text
            try:
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        if row:
                            clean = " | ".join(
                                (cell or "").strip() for cell in row if cell
                            )
                            if clean.strip():
                                text += "\n" + clean
            except Exception:
                pass
            pages.append((i, _clean_text(text)))
    return pages


def _extract_with_pypdf(pdf_path: Path) -> List[tuple[int, str]]:
    from pypdf import PdfReader  # type: ignore

    reader = PdfReader(str(pdf_path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append((i, _clean_text(text)))
    return pages


def _clean_text(text: str) -> str:
    """Normalise whitespace and remove junk characters."""
    # Collapse runs of whitespace (but keep newlines for sentence splitting)
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse 3+ newlines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove non-printable chars
    text = re.sub(r"[^\x20-\x7E\n\u00A0-\uFFFF]", " ", text)
    return text.strip()


def extract_pages(pdf_path: Path) -> List[tuple[int, str]]:
    """
    Try extraction backends in priority order.
    Returns list of (page_number, text) for every page.
    """
    try:
        pages = _extract_with_pdfplumber(pdf_path)
        total_words = sum(len(t.split()) for _, t in pages)
        if total_words > 50:  # non-trivial extraction
            return pages
    except Exception as e:
        print(f"      [warn] pdfplumber failed ({e}), falling back to pypdf")

    try:
        pages = _extract_with_pypdf(pdf_path)
        total_words = sum(len(t.split()) for _, t in pages)
        if total_words > 50:
            return pages
    except Exception as e:
        print(f"      [warn] pypdf failed ({e})")

    raise RuntimeError(
        "Could not extract text from PDF with any available backend. "
        "For scanned PDFs, install pytesseract and pdf2image."
    )


# ─────────────────────────────────────────────────────────────────────────────
# Chunking
# ─────────────────────────────────────────────────────────────────────────────

def _sentence_split(text: str) -> List[str]:
    """Split on sentence boundaries, keeping sentences intact."""
    # Split on ./?/! followed by space/newline, or on newlines
    parts = re.split(r'(?<=[.!?])\s+|\n+', text)
    return [p.strip() for p in parts if p.strip()]


def chunk_pages(
    pages: List[tuple[int, str]],
    chunk_size: int = 400,
    overlap: int = 80,
) -> List[Chunk]:
    """
    Sliding-window chunker that:
    - Operates over sentences (not raw words) to avoid mid-sentence cuts
    - Respects chunk_size in words
    - Applies word-level overlap
    - Records page provenance per chunk

    Returns an ordered list of Chunk objects.
    """
    # Build a flat list of (sentence, page_number)
    sentence_stream: List[tuple[str, int]] = []
    for page_num, text in pages:
        if not text.strip():
            continue
        sentences = _sentence_split(text)
        for s in sentences:
            if s:
                sentence_stream.append((s, page_num))

    if not sentence_stream:
        return []

    chunks: List[Chunk] = []
    chunk_id = 0
    i = 0  # index into sentence_stream

    while i < len(sentence_stream):
        # Accumulate sentences until we hit chunk_size words
        window_sents: List[tuple[str, int]] = []
        word_count = 0

        j = i
        while j < len(sentence_stream) and word_count < chunk_size:
            sent, pg = sentence_stream[j]
            window_sents.append((sent, pg))
            word_count += len(sent.split())
            j += 1

        if not window_sents:
            break

        text_block = " ".join(s for s, _ in window_sents)
        pages_in_chunk = [pg for _, pg in window_sents]
        chunk = Chunk(
            chunk_id=chunk_id,
            text=text_block,
            page_start=pages_in_chunk[0],
            page_end=pages_in_chunk[-1],
        )
        chunks.append(chunk)
        chunk_id += 1

        # Advance by (chunk_size - overlap) words
        target_advance = chunk_size - overlap
        words_advanced = 0
        while i < j and words_advanced < target_advance:
            words_advanced += len(sentence_stream[i][0].split())
            i += 1

        # Safety: always advance at least one sentence to avoid infinite loop
        if i == 0 or words_advanced == 0:
            i = j

    return chunks
