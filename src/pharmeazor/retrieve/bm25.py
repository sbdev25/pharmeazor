"""BM25 retrieval over passages (keyword baseline)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from rank_bm25 import BM25Okapi

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)?")


def tokenize(text: str) -> list[str]:
    """Lowercase, fold accents, keep digits (decimals stay in one token)."""
    folded = unicodedata.normalize("NFKD", text or "")
    folded = "".join(c for c in folded if not unicodedata.combining(c)).lower()
    return _TOKEN_RE.findall(folded)


def load_passages(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


class Bm25Index:
    def __init__(self, passages: list[dict]):
        self.passages = passages
        self._bm25 = BM25Okapi([tokenize(p["text"]) for p in passages])

    def top_k(self, query: str, k: int = 3) -> list[tuple[dict, float]]:
        scores = self._bm25.get_scores(tokenize(query))
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [(self.passages[i], float(scores[i])) for i in order]
