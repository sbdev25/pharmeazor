import pandas as pd

from pharmeazor.normalize.matcher import DrugMatcher


def _dict2():
    return pd.DataFrame(
        {
            "source_sheet_row": ["10", "11", "12", "13", "14", "15", "16", "17", "18"],
            "brand_norm": [
                "BISOCOR",
                "BISOLOL",
                "RIFEX 150",
                "RIFEX 120",
                "RIFEX 180",
                "TWINBR",
                "TWINBR",
                "AMLOR",
                "AMLOBES",
            ],
            "dci_norm": [
                "BISOPROLOL FUMARATE",
                "BISOPROLOL HEMIFUMARATE",
                "RIFAMPICINE",
                "RIFAMPICINE",
                "RIFAMPICINE",
                "GAMMA",
                "DELTA",
                "AMLODIPINE",
                "AMLODIPINE BESILATE",
            ],
        }
    )


def test_salt_or_longer_form_is_ambiguous_with_candidates():
    res = DrugMatcher(_dict2()).match("bisoprolol")
    assert res.status == "ambiguous"
    assert res.kind == "salt_or_longer_form"
    assert res.candidates == ["BISOPROLOL FUMARATE", "BISOPROLOL HEMIFUMARATE"]
    assert res.n_candidates == 2
    assert not hasattr(res, "atc")  # an ATC code is never returned


def test_exact_dci_wins_over_longer_forms():
    res = DrugMatcher(_dict2()).match("amlodipine")
    assert (res.status, res.kind, res.dcis) == ("match", "exact", ["AMLODIPINE"])


def test_digit_only_difference_is_never_resolved():
    m = DrugMatcher(_dict2())
    res = m.match("RIFEX 100")
    assert res.status == "ambiguous"
    assert res.kind == "digit_mismatch"
    assert set(res.candidates) == {"RIFEX 120", "RIFEX 150", "RIFEX 180"}
    assert m.match("RIFEX 150").rows == ["12"]


def test_letter_typo_keeps_the_digits():
    res = DrugMatcher(_dict2()).match("RIFAX 150")
    assert (res.status, res.kind, res.rows) == ("match", "fuzzy", ["12"])


def test_exact_text_with_two_dcis_is_ambiguous():
    res = DrugMatcher(_dict2()).match("twinbr")
    assert (res.status, res.kind) == ("ambiguous", "exact")
    assert res.candidates == ["DELTA", "GAMMA"]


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


def test_salt_typo_is_never_a_silent_wrong_match():
    res = DrugMatcher(_dict2()).match("bisoprolo")
    assert res.status == "not_found"
    assert not res.dcis
