"""Tests for verify/number_check.py. Sample texts are invented and carry no
drug facts: they only exercise the matching rules."""

import pytest

from pharmeazor.verify.number_check import CheckResult, check_numbers


def ok(answer: str, *passages: str) -> bool:
    return check_numbers(answer, list(passages)).ok


def test_same_dose_is_supported():
    assert ok("Dose : 500 mg.", "Posologie : 500 mg par prise.")


def test_missing_number_is_reported():
    res = check_numbers("Dose : 600 mg.", ["Posologie : 500 mg par prise."])
    assert res == CheckResult(ok=False, unsupported=["600 mg"])


def test_unit_mismatch_fails():
    assert not ok("500 g", "500 mg")


def test_decimal_comma_matches_dot():
    assert ok("1,5 g", "dose de 1.5 g")


def test_decimal_dot_matches_comma():
    assert ok("1.5 g", "dose de 1,5 g")


def test_trailing_zero_is_equal():
    assert ok("0,50 g", "0.5 g")


def test_non_breaking_space():
    assert ok("500\u00a0mg", "500 mg")
    assert ok("500 mg", "500\u00a0mg")


def test_narrow_non_breaking_space():
    assert ok("1\u202fg", "1 g")


def test_range_present_in_passage():
    assert ok("500 mg à 1 g", "de 500 mg à 1 g par jour")


def test_range_split_in_passage_fails_closed():
    assert not ok("500 mg à 1 g", "500 mg le matin. Ailleurs : 1 g maximum.")


def test_frequency_range():
    assert ok("2 à 3 fois par jour", "à prendre 2 à 3 fois par jour")


def test_frequency_range_mismatch():
    assert not ok("2 à 3 fois par jour", "à prendre 2 fois par jour")


def test_hyphen_range_equals_a_range():
    assert ok("500-1000 mg", "500 à 1000 mg")


def test_percent_with_and_without_space():
    assert ok("5 %", "5% de la solution")


def test_hours_synonyms():
    assert ok("toutes les 6 heures", "toutes les 6 h")


def test_days_synonyms():
    assert ok("pendant 5 jours", "durée : 5 j")


def test_thousands_separator():
    assert ok("1 000 mg", "1000 mg")


def test_no_numbers_is_ok():
    assert check_numbers("Aucune donnée chiffrée.", []) == CheckResult(True, [])


def test_numbers_without_passages_fail_closed():
    res = check_numbers("Dose : 500 mg.", [])
    assert not res.ok and res.unsupported == ["500 mg"]


def test_number_in_second_passage():
    assert ok("3 jours", "texte sans chiffre", "traitement de 3 jours")


def test_mg_per_kg_is_not_mg_per_kg_per_day():
    assert ok("10 mg/kg/jour", "10 mg/kg/jour")
    assert not ok("10 mg/kg", "10 mg/kg/jour")


def test_fraction_needs_same_fraction():
    assert ok("1/2 comprimé", "1/2 comprimé le soir")
    assert not ok("1/2 comprimé", "un demi comprimé")


def test_list_numbering_is_ignored():
    assert ok("1. Prendre 500 mg\n2. Boire de l'eau", "500 mg")


def test_citation_markers_are_ignored():
    assert ok("500 mg [1]", "500 mg")


def test_case_insensitive_units():
    assert ok("500 MG", "500 mg")


def test_number_attached_to_letters_is_not_a_dose():
    assert ok("vitamine B12", "")


def test_unitless_number_needs_same_value():
    assert ok("3 comprimés", "3 comprimés par jour")
    assert not ok("3 comprimés", "4 comprimés par jour")


def test_only_unsupported_numbers_are_listed():
    res = check_numbers("500 mg puis 700 mg", ["500 mg"])
    assert res.unsupported == ["700 mg"]


def test_bad_input_types_fail_closed():
    assert not check_numbers("500 mg", None).ok  # type: ignore[arg-type]
    assert not check_numbers("500 mg", [None]).ok  # type: ignore[list-item]
    assert not check_numbers(None, ["500 mg"]).ok  # type: ignore[arg-type]


def test_empty_answer_is_ok():
    assert check_numbers("", ["500 mg"]).ok


@pytest.mark.parametrize("answer", ["1 g", "1000 mg"])
def test_no_unit_conversion(answer):
    # strict on purpose: "1 g" and "1000 mg" are different strings of evidence
    assert ok(answer, answer) and not ok(answer, "1 g" if answer == "1000 mg" else "1000 mg")
