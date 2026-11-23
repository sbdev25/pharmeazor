"""BM25 retrieval over passages (keyword baseline)."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from rank_bm25 import BM25Okapi

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.,][0-9]+)?")
_ANSM_NAME_RE = re.compile(r"^drug_[ab]:[ \t]*(.*)$", re.MULTILINE)


def fold(text: str) -> str:
    """Lowercase and drop accents."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def tokenize(text: str) -> list[str]:
    """Lowercase, fold accents, keep digits (decimals stay in one token)."""
    return _TOKEN_RE.findall(fold(text))


def load_passages(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def matches_drug(passage: dict, drugs: list[str]) -> bool:
    """True if the passage belongs to one of the drugs (accent and case insensitive).

    ANPP and ministry passages: the document's drug_name must equal the drug.
    ANSM passages: the drug must appear in a drug_a or drug_b line. Notes and
    descriptions are not read, so entries filed under a class name do not match.
    No drug given: everything matches (no filter).
    """
    wanted = [fold(d).strip() for d in drugs if d and d.strip()]
    if not wanted:
        return True
    if passage.get("source_name") == "ansm":
        found = _ANSM_NAME_RE.findall(passage.get("text") or "")
        names = " ".join(fold(m) for m in found)
        return any(w in names for w in wanted)
    return fold(passage.get("drug_name") or "").strip() in wanted


class Bm25Index:
    def __init__(self, passages: list[dict]):
        self.passages = passages
        self._bm25 = BM25Okapi([tokenize(p["text"]) for p in passages])

    def top_k(
        self, query: str, k: int = 3, drugs: list[str] | None = None
    ) -> list[tuple[dict, float]]:
        """Score the whole corpus, then keep only passages matching `drugs` (if any)."""
        scores = self._bm25.get_scores(tokenize(query))
        candidates = range(len(scores))
        if drugs:
            candidates = [i for i in candidates if matches_drug(self.passages[i], drugs)]
        order = sorted(candidates, key=lambda i: scores[i], reverse=True)[:k]
        return [(self.passages[i], float(scores[i])) for i in order]
