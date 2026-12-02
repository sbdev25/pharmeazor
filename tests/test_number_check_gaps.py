"""Failing-first tests for the five gaps M1 found in #113 (development set)."""

import pytest

from pharmeazor.verify.number_check import check_numbers

MUST_FAIL = [
    ("1000 mg/24 h", "1000 mg"),
    ("120 mg/5 ml", "120 mg"),
    ("10 mg/ml", "10 mg"),
    ("10 mg", "10 mg/ml"),
    ("500 mgs", "500 jours"),
    ("500 mgs", "500 mg"),
    ("trois fois par jour", "une fois par jour"),
    ("1.000 mg", "1 mg"),
    ("1,000 mg", "1 mg"),
]

MUST_PASS = [
    ("1000 mg/24 h", "1000 mg/24 h"),
    ("120 mg/5 ml", "120 mg/5 ml"),
    ("10 mg/ml", "10 mg/ml"),
    ("trois fois par jour", "trois fois par jour"),
    ("3 fois par jour", "trois fois par jour"),
    ("une fois par jour", "1 fois par jour"),
    ("deux à trois fois par jour", "2 à 3 fois par jour"),
    ("1.000 mg", "1.000 mg"),
    ("0,500 g", "0.5 g"),
    ("1 000 mg", "1 000 mg"),
    ("500 mg", "500 mg"),
]


@pytest.mark.parametrize(("answer", "passage"), MUST_FAIL)
def test_gap_is_blocked(answer, passage):
    assert check_numbers(answer, [passage]).ok is False


@pytest.mark.parametrize(("answer", "passage"), MUST_PASS)
def test_same_value_still_passes(answer, passage):
    assert check_numbers(answer, [passage]).ok is True
