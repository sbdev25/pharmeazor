"""Tests for the patient age exception. Invented texts, no drug facts."""

import pytest

from pharmeazor.verify.number_check import check_numbers
from pharmeazor.verify.patient_age import without_patient_age

QUESTION = "Quelles precautions chez un patient fictif de 70 ans ?"


def passes(answer: str, question: str = QUESTION) -> bool:
    return check_numbers(without_patient_age(answer, question)[0], ["surveiller"]).ok


def test_repeated_patient_age_passes():
    assert passes("Chez un patient de 70 ans, surveiller.")
    assert without_patient_age("un patient de 70 ans", QUESTION)[1] == ["70"]


@pytest.mark.parametrize(
    "answer",
    [
        "A partir de 70 ans, surveiller.",
        "Chez les patients de plus de 70 ans, surveiller.",
        "Chez un patient de 75 ans, surveiller.",
        "Chez un patient de 70 ans, prendre 70 mg.",
    ],
)
def test_other_numbers_stay_blocked(answer):
    assert not passes(answer)


def test_nothing_is_skipped_without_an_age_in_the_question():
    assert not passes("Chez un patient de 70 ans, surveiller.", "Quelles precautions ?")
