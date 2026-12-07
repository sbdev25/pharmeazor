"""Tests for the two over-block fixes (development set)."""

import pytest

from pharmeazor.verify.number_check import check_numbers


@pytest.mark.parametrize(
    ("answer", "passage"),
    [
        ("10 pour cent", "10 %"),
        ("10 pourcent", "10 %"),
        ("10 pour-cent", "10 %"),
        ("2,5 pour cent", "2,5 %"),
        ("dix pour cent", "10 %"),
        ("10 %", "10 pour cent"),
        ("3", "3 mg"),
    ],
)
def test_now_passes(answer, passage):
    assert check_numbers(answer, [passage]).ok


@pytest.mark.parametrize(
    ("answer", "passage"),
    [
        ("10 pour cent", "20 %"),
        ("10 pour cent", "10 mg"),
        ("3", "4 mg"),
        ("3", "30 mg"),
        ("3", "3,5 mg"),
        ("3 mg", "3"),
        ("3 mg", "3 g"),
        ("1 g", "1000 mg"),
        ("3 comprimés", "3 mg"),
        ("500 mgs", "500 mg"),
    ],
)
def test_still_blocked(answer, passage):
    assert not check_numbers(answer, [passage]).ok
