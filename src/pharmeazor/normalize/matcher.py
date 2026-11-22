"""Name matcher v2: exact text first, then longer forms, then fuzzy matching.

Ambiguity is flagged, never silently settled, and no ATC code is ever returned.
Kinds: exact | fuzzy | salt_or_longer_form | digit_mismatch.
"""

import re
from dataclasses import dataclass, field

import pandas as pd
from rapidfuzz import fuzz, process

from pharmeazor.normalize.text import normalize

MAX_CANDIDATES = 25


def _digits(text: str) -> tuple[str, ...]:
    """Digit sequences of a text, in order: 'RIFEX 150' gives ('150',)."""
    return tuple(re.findall(r"\d+", text))


def _tokens(text: str) -> set[str]:
    return {t for t in re.split(r"[ +/]", text) if t}


@dataclass
class MatchResult:
    query: str
    status: str  # match | ambiguous | not_found
    kind: str = ""  # exact | fuzzy | salt_or_longer_form | digit_mismatch
    dcis: list[str] = field(default_factory=list)
    rows: list[str] = field(default_factory=list)
    score: float = 0.0
    candidates: list[str] = field(default_factory=list)
    n_candidates: int = 0  # total candidates, candidates itself is capped


class DrugMatcher:
    def __init__(self, dictionary: pd.DataFrame, cutoff: float = 85.0, margin: float = 5.0):
        self.cutoff, self.margin = cutoff, margin
        self.by_text: dict[str, list[int]] = {}
        self.df = dictionary.reset_index(drop=True)
        for col in ("brand_norm", "dci_norm"):
            for idx, txt in self.df[col].items():
                self.by_text.setdefault(txt, []).append(idx)
        self.texts = list(self.by_text)
        self._dci_tokens = {t: _tokens(t) for t in set(self.df["dci_norm"]) if t}

    def _info(self, text: str) -> tuple[list[str], list[str]]:
        sub = self.df.loc[self.by_text[text]]
        return sorted(set(sub["dci_norm"])), sorted(set(sub["source_sheet_row"].astype(str)))

    def _longer_forms(self, q: str) -> list[str]:
        """DCI texts that contain every word of the query plus more (salt, combination...)."""
        qt = _tokens(q)
        if not qt:
            return []
        found = [t for t, tk in self._dci_tokens.items() if t != q and qt < tk]
        return sorted(found, key=lambda t: (len(t), t))

    def match(self, query: str) -> MatchResult:
        q = normalize(query)
        if not q:
            return MatchResult(query, "not_found")
        if q in self.by_text:
            dcis, rows = self._info(q)
            status = "match" if len(dcis) == 1 else "ambiguous"
            candidates = [] if len(dcis) == 1 else dcis
            return MatchResult(query, status, "exact", dcis, rows, 100.0, candidates)
        longer = self._longer_forms(q)
        if longer:
            rows = sorted({r for t in longer for r in self._info(t)[1]})
            shown = longer[:MAX_CANDIDATES]
            return MatchResult(
                query, "ambiguous", "salt_or_longer_form", shown, rows, 0.0, shown, len(longer)
            )
        res = process.extract(q, self.texts, scorer=fuzz.ratio, limit=20, score_cutoff=self.cutoff)
        if not res:
            return MatchResult(query, "not_found")
        same = [r for r in res if _digits(r[0]) == _digits(q)]
        if not same:
            cands = [t for t, _, _ in res]
            dcis = sorted({d for t in cands for d in self._info(t)[0]})
            rows = sorted({r for t in cands for r in self._info(t)[1]})
            return MatchResult(
                query, "ambiguous", "digit_mismatch", dcis, rows, res[0][1], cands, len(cands)
            )
        top_text, top_score, _ = same[0]
        top_dcis, top_rows = self._info(top_text)
        rivals = [
            t
            for t, s, _ in same[1:]
            if top_score - s < self.margin and self._info(t)[0] != top_dcis
        ]
        if len(top_dcis) > 1 or rivals:
            return MatchResult(
                query, "ambiguous", "fuzzy", top_dcis, top_rows, top_score, [top_text, *rivals]
            )
        return MatchResult(query, "match", "fuzzy", top_dcis, top_rows, top_score, [top_text])
