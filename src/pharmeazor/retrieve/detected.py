"""Detected filter: drug and category found from the raw question (no oracle).

Rule: exactly one clean drug gives a drug filter; none, or two or more, give no
drug filter (the pool stays wide rather than narrowed on a guess). The category
comes from the query_names rules, which are a DEVELOPMENT-set figure.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from pathlib import Path

import pandas as pd

from pharmeazor.normalize.matcher import DrugMatcher
from pharmeazor.normalize.query_names import query_names

REQUIRED_COLUMNS = {"brand_norm", "dci_norm", "source_sheet_row"}


def load_matcher(path: str | Path) -> DrugMatcher:
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"{path}: missing columns {sorted(missing)}")
    return DrugMatcher(df)


def load_known(path: str | Path) -> list[str]:
    """DCIs of the pilot drugs (role = pilot)."""
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return [r["dci_drug_list"] for r in rows if r.get("role") == "pilot" and r.get("dci_drug_list")]


class Detector:
    """Callable question -> (drug, category); counts questions left unfiltered."""

    def __init__(self, matcher: DrugMatcher, known: list[str]):
        self._matcher = matcher
        self._known = known
        self.n_calls = 0
        self.n_unfiltered = 0

    def __call__(self, question: str) -> tuple[str | None, str | None]:
        found = query_names(question, self._matcher, self._known)
        names = found.filter_drugs
        drug = names[0] if len(names) == 1 else None
        self.n_calls += 1
        if drug is None:
            self.n_unfiltered += 1
        return drug, found.category


def make_detector(
    matcher: DrugMatcher, known: list[str]
) -> Callable[[str], tuple[str | None, str | None]]:
    return Detector(matcher, known)
