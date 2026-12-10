# tests/test_rank_missed.py
from scripts.rank_missed import fmt_rank, norm, rank_of


def test_rank_of_is_one_based_and_first_reference() -> None:
    assert rank_of(["a", "b", "c"], {"c", "b"}) == 2
    assert rank_of(["a"], {"z"}) is None
    assert rank_of([], {"z"}) is None


def test_fmt_rank_marks_absent_with_list_length() -> None:
    assert fmt_rank(3, 10) == "3"
    assert fmt_rank(None, 4536) == ">4536"


def test_norm_strips_accents_and_case() -> None:
    assert norm("Ibuprofène") == "ibuprofene"
