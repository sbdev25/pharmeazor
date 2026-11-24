"""Deterministic relevance filter for ONE page of text (no LLM, no network).

A page is "relevant" when it carries leaflet/RCP content. The rules use only
page length and French section-title words, not medical knowledge.
The threshold was chosen on our 64 labelled Pharm'Net pages (see
docs/report/relevance_results.md): it is in-sample, so treat it as a baseline.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MIN_CONTENT_CHARS = 450

_SECTION_WORDS = re.compile(
    r"indication|contre.?indication|posologie|effet|interaction|composition"
    r"|forme pharmaceutique",
    re.IGNORECASE,
)

RELEVANT = "relevant"
NOT_RELEVANT = "not relevant"
UNREADABLE = "unreadable"


@dataclass(frozen=True)
class RelevanceDecision:
    label: str
    reason: str


def classify_page(page_text: str) -> RelevanceDecision:
    """Decide the label of one page from its text only."""
    text = re.sub(r"\s+", " ", page_text).strip()
    if not text:
        return RelevanceDecision(UNREADABLE, "no text on the page")
    if _SECTION_WORDS.search(text):
        return RelevanceDecision(RELEVANT, "section title word found")
    if len(text) >= MIN_CONTENT_CHARS:
        return RelevanceDecision(RELEVANT, f"long page ({len(text)} chars)")
    return RelevanceDecision(NOT_RELEVANT, f"short page without section words ({len(text)} chars)")


def evaluate(pairs: list[tuple[str, str]]) -> dict[str, float | int]:
    """Score (gold, predicted) label pairs; the positive class is "relevant".

    Pages whose gold or predicted label is "unreadable" are excluded and counted.
    """
    kept = [p for p in pairs if UNREADABLE not in p]
    tp = sum(g == RELEVANT and p == RELEVANT for g, p in kept)
    fp = sum(g == NOT_RELEVANT and p == RELEVANT for g, p in kept)
    fn = sum(g == RELEVANT and p == NOT_RELEVANT for g, p in kept)
    tn = sum(g == NOT_RELEVANT and p == NOT_RELEVANT for g, p in kept)
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "excluded": len(pairs) - len(kept),
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
    }
