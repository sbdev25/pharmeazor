import pandas as pd

from pharmeazor.normalize.matcher import DrugMatcher


def _dict():
    return pd.DataFrame(
        {
            "source_sheet_row": ["1", "2", "3", "4"],
            "brand_norm": ["ALPHAZIN", "ALPHAZON", "BETACOR", "SHARED"],
            "dci_norm": ["ALPHA", "ALPHB", "BETA", "ALPHA"],
        }
    ).assign(extra="x")


def test_exact_dci_and_brand():
    m = DrugMatcher(_dict())
    assert m.match("alpha").status == "match"
    assert m.match("Betacor").dcis == ["BETA"]


def test_typo_fuzzy_match():
    assert DrugMatcher(_dict()).match("BETACORR").status == "match"


def test_near_brands_are_ambiguous():
    assert DrugMatcher(_dict()).match("ALPHAZEN").status == "ambiguous"


def test_not_found():
    assert DrugMatcher(_dict()).match("ZZZZZZZZ").status == "not_found"
