"""Name matcher v1: exact first, then fuzzy; ambiguity is flagged, never silently settled."""

from dataclasses import dataclass, field

import pandas as pd
from rapidfuzz import fuzz, process

from pharmeazor.normalize.text import normalize


@dataclass
class MatchResult:
    query: str
    status: str  # match | ambiguous | not_found
    kind: str = ""  # exact | fuzzy
    dcis: list[str] = field(default_factory=list)
    rows: list[str] = field(default_factory=list)
    score: float = 0.0
    candidates: list[str] = field(default_factory=list)


class DrugMatcher:
    def __init__(self, dictionary: pd.DataFrame, cutoff: float = 85.0, margin: float = 5.0):
        self.cutoff, self.margin = cutoff, margin
        self.by_text: dict[str, list[int]] = {}
        self.df = dictionary.reset_index(drop=True)
        for col in ("brand_norm", "dci_norm"):
            for idx, txt in self.df[col].items():
                self.by_text.setdefault(txt, []).append(idx)
        self.texts = list(self.by_text)

    def _info(self, text: str) -> tuple[list[str], list[str]]:
        sub = self.df.loc[self.by_text[text]]
        return sorted(set(sub["dci_norm"])), sorted(set(sub["source_sheet_row"].astype(str)))

    def match(self, query: str) -> MatchResult:
        q = normalize(query)
        if not q:
            return MatchResult(query, "not_found")
        if q in self.by_text:
            dcis, rows = self._info(q)
            status = "match" if len(dcis) == 1 else "ambiguous"
            candidates = [] if len(dcis) == 1 else dcis
            return MatchResult(query, status, "exact", dcis, rows, 100.0, candidates)
        res = process.extract(q, self.texts, scorer=fuzz.ratio, limit=8, score_cutoff=self.cutoff)
        if not res:
            return MatchResult(query, "not_found")
        top_text, top_score, _ = res[0]
        top_dcis, top_rows = self._info(top_text)
        rivals = [
            t for t, s, _ in res[1:] if top_score - s < self.margin and self._info(t)[0] != top_dcis
        ]
        if len(top_dcis) > 1 or rivals:
            return MatchResult(
                query, "ambiguous", "fuzzy", top_dcis, top_rows, top_score, [top_text, *rivals]
            )
        return MatchResult(query, "match", "fuzzy", top_dcis, top_rows, top_score, [top_text])
