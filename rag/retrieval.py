"""
rag/retrieval.py
----------------
Hybrid retriever:
  • Sparse leg: TF-IDF (sklearn) — BM25-style keyword matching
  • Dense leg:  TF-IDF + SVD (LSA) cosine similarity — captures semantics
                without needing internet-downloaded embedding models

Scores are fused with Reciprocal Rank Fusion (RRF).

No external model downloads required — runs offline.
"""

from __future__ import annotations

import math
import re
from typing import List, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

from .ingestion import Chunk


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _preprocess(text: str) -> str:
    """Lower + strip special chars, keep numbers."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s\-\.]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# ─────────────────────────────────────────────────────────────────────────────
# Retriever
# ─────────────────────────────────────────────────────────────────────────────

class HybridRetriever:
    """
    Builds two TF-IDF indices over the corpus:
      1. Sparse: standard TF-IDF vectors + cosine (approximates BM25)
      2. Dense:  TF-IDF + TruncatedSVD (LSA) vectors + cosine

    Fuses rankings with Reciprocal Rank Fusion.
    """

    def __init__(self, chunks: List[Chunk], n_components: int = 150):
        self.chunks = chunks
        corpus = [_preprocess(c.text) for c in chunks]

        # ── Sparse index ─────────────────────────────────────────────────────
        n_docs = len(corpus)
        # max_df must produce at least min_df docs; for small corpora use 1.0
        max_df = 0.90 if n_docs >= 10 else 1.0
        self._sparse_vec = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=1,
            max_df=max_df,
            sublinear_tf=True,    # log(1+tf) — brings TF-IDF closer to BM25
        )
        self._sparse_matrix = self._sparse_vec.fit_transform(corpus)  # (N, vocab)

        # ── Dense index (LSA) ────────────────────────────────────────────────
        actual_components = min(n_components, len(chunks) - 1, self._sparse_matrix.shape[1] - 1)
        actual_components = max(actual_components, 1)

        self._svd = TruncatedSVD(n_components=actual_components, random_state=42)
        dense_raw = self._svd.fit_transform(self._sparse_matrix)
        self._dense_matrix = normalize(dense_raw, norm="l2")   # (N, K)

    # ── Query encoding ────────────────────────────────────────────────────────

    def _encode_sparse(self, query: str) -> np.ndarray:
        return self._sparse_vec.transform([_preprocess(query)])

    def _encode_dense(self, query: str) -> np.ndarray:
        sparse_q = self._encode_sparse(query)
        dense_q = self._svd.transform(sparse_q)
        return normalize(dense_q, norm="l2")

    # ── Retrieval ─────────────────────────────────────────────────────────────

    def retrieve(
        self,
        query: str,
        top_k: int = 6,
    ) -> List[Tuple[Chunk, float]]:
        """
        Returns top-k (chunk, fused_score) pairs, sorted descending.
        """
        n = len(self.chunks)

        # Sparse scores
        sparse_q = self._encode_sparse(query)
        sparse_scores = cosine_similarity(sparse_q, self._sparse_matrix).flatten()

        # Dense scores
        dense_q = self._encode_dense(query)
        dense_scores = cosine_similarity(dense_q, self._dense_matrix).flatten()

        # RRF fusion  — k=60 is standard
        k_rrf = 60
        sparse_ranks = _rank_array(sparse_scores)
        dense_ranks = _rank_array(dense_scores)
        fused = np.array([
            1.0 / (k_rrf + sparse_ranks[i]) + 1.0 / (k_rrf + dense_ranks[i])
            for i in range(n)
        ])

        top_indices = np.argsort(fused)[::-1][:top_k]
        return [(self.chunks[i], float(fused[i])) for i in top_indices]

    def retrieve_with_debug(
        self, query: str, top_k: int = 6
    ) -> List[Tuple[Chunk, float, float, float]]:
        """
        Like retrieve() but also returns (sparse_score, dense_score)
        for debug display.
        """
        n = len(self.chunks)
        sparse_q = self._encode_sparse(query)
        dense_q = self._encode_dense(query)

        sparse_scores = cosine_similarity(sparse_q, self._sparse_matrix).flatten()
        dense_scores = cosine_similarity(dense_q, self._dense_matrix).flatten()

        k_rrf = 60
        sparse_ranks = _rank_array(sparse_scores)
        dense_ranks = _rank_array(dense_scores)
        fused = np.array([
            1.0 / (k_rrf + sparse_ranks[i]) + 1.0 / (k_rrf + dense_ranks[i])
            for i in range(n)
        ])

        top_indices = np.argsort(fused)[::-1][:top_k]
        return [
            (
                self.chunks[i],
                float(fused[i]),
                float(sparse_scores[i]),
                float(dense_scores[i]),
            )
            for i in top_indices
        ]


def _rank_array(scores: np.ndarray) -> np.ndarray:
    """Returns ranks (1 = best) for a score array."""
    order = np.argsort(scores)[::-1]
    ranks = np.empty_like(order)
    ranks[order] = np.arange(1, len(scores) + 1)
    return ranks
