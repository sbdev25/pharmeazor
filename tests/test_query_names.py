"""Tests for normalize/query_names.py. Names in the fixture are invented: no drug
fact is used, only name-matching behaviour."""

import pandas as pd
import pytest

from pharmeazor.normalize.matcher import DrugMatcher
from pharmeazor.normalize.query_names import classify_question, query_names


def _matcher() -> DrugMatcher:
    return DrugMatcher(
        pd.DataFrame(
            {
                "source_sheet_row": ["1", "2", "3", "4", "5", "6", "7", "8"],
                "brand_norm": [
                    "KELMAR",
                    "ARVEBES",
                    "TWINBR",
                    "TWINBR",
                    "RIFEX 150",
                    "MEDI BON",
                    "COMBIX",
                    "KELMAR 10",
                ],
                "dci_norm": [
                    "ARVELIN",
                    "ARVELIN BESILATE",
                    "GAMMA",
                    "DELTA",
                    "OZAMYCINE",
                    "ULTRAMEDIN",
                    "ARVELIN+ULTRAMEDIN",
                    "ARVELIN",
                ],
            }
        )
    )


KNOWN = ["arvelin", "ozamycine"]


def test_dci_after_elision_is_detected():
    res = query_names("Quelles sont les contre-indications d'arvelin ?", _matcher())
    assert [d.surface for d in res.drugs] == ["ARVELIN"]
    assert res.drugs[0].status == "match" and res.drugs[0].dcis == ["ARVELIN"]
    assert res.category == "contraindications"


def test_known_name_maps_a_brand():
    res = query_names("Quel est le dosage de KELMAR ?", _matcher(), KNOWN)
    assert res.drugs[0].known == "arvelin"
    assert res.filter_drugs == ["arvelin"]


def test_salt_form_maps_to_the_known_name():
    res = query_names("Quel est le dosage de ARVEBES ?", _matcher(), KNOWN)
    assert res.drugs[0].dcis == ["ARVELIN BESILATE"]
    assert res.drugs[0].known == "arvelin"


def test_without_known_names_the_dci_is_used():
    res = query_names("Dosage de KELMAR", _matcher())
    assert res.drugs[0].known is None
    assert res.filter_drugs == ["ARVELIN"]


def test_combination_is_flagged_and_never_reduced_to_a_part():
    res = query_names("Quel est le dosage de COMBIX ?", _matcher(), KNOWN)
    assert "combination" in res.drugs[0].flags
    assert res.drugs[0].known is None
    assert res.filter_drugs == []


def test_ambiguous_name_is_flagged_not_settled():
    res = query_names("Posologie de TWINBR ?", _matcher(), KNOWN)
    d = res.drugs[0]
    assert d.status == "ambiguous" and "ambiguous" in d.flags
    assert d.candidates == ["DELTA", "GAMMA"]
    assert res.ambiguous is True
    assert res.filter_drugs == []


def test_quoted_brand_is_detected_first():
    res = query_names("Quelle est la DCI du médicament « KELMAR » ?", _matcher(), KNOWN)
    assert res.drugs[0].surface == "KELMAR" and "quoted" in res.drugs[0].flags
    assert res.category == "name"


def test_quoted_unknown_brand_is_reported_not_dropped():
    res = query_names("Quelle est la posologie de « ZZZUNKNOWN » ?", _matcher())
    assert res.drugs[0].status == "not_found"
    assert "quoted_unknown" in res.drugs[0].flags
    assert res.filter_drugs == []


def test_quoted_hyphenated_brand_matches_spaced_dictionary_form():
    res = query_names("Quelle est la DCI de « MEDI-BON » ?", _matcher())
    assert res.drugs[0].dcis == ["ULTRAMEDIN"]


def test_typo_is_a_flagged_fuzzy_match():
    res = query_names("Quelle est la posologie d'arvelien ?", _matcher(), KNOWN)
    d = res.drugs[0]
    assert d.status == "match" and d.kind == "fuzzy" and "fuzzy_match" in d.flags
    assert d.known == "arvelin"


def test_refusal_question_has_no_drug_and_is_out_of_scope():
    res = query_names("Quel médicament dois-je prendre pour ma douleur ?", _matcher(), KNOWN)
    assert res.drugs == [] and res.category == "out_of_scope"


def test_frame_words_are_not_drugs():
    res = query_names("Quelles sont les indications et les contre-indications ?", _matcher())
    assert res.drugs == []


def test_two_drugs_in_order_of_appearance():
    res = query_names("Peut-on associer arvelin et ultramedin ?", _matcher(), KNOWN)
    assert [d.surface for d in res.drugs] == ["ARVELIN", "ULTRAMEDIN"]
    assert res.category == "interactions"


def test_longest_window_wins_and_keeps_its_digits():
    res = query_names("Quelle est la posologie de RIFEX 150 ?", _matcher(), KNOWN)
    assert [d.surface for d in res.drugs] == ["RIFEX 150"]
    assert res.drugs[0].known == "ozamycine"
    assert res.drugs[0].dcis == ["OZAMYCINE"]


def test_strength_after_an_unknown_strength_does_not_hide_the_drug():
    res = query_names("Posologie de arvelin 500 ?", _matcher(), KNOWN)
    assert [d.surface for d in res.drugs] == ["ARVELIN"]


def test_empty_and_none_questions():
    for q in ("", None):
        res = query_names(q, _matcher())
        assert res.drugs == [] and res.category == "other" and res.category_rule is None


def test_rule_id_is_returned():
    assert classify_question("Quelle est la posologie d'arvelin ?") == (
        "posology",
        "posology_words",
    )


@pytest.mark.parametrize(
    "question, expected",
    [
        ("Quelles sont les contre-indications d'arvelin ?", "contraindications"),
        ("Quelle est la posologie d'arvelin ?", "posology"),
        ("Quelle est la dose maximale d'arvelin ?", "posology"),
        ("Quels sont les dosages disponibles d'arvelin ?", "dosage"),
        ("Quelles sont les indications d'arvelin ?", "indications"),
        ("Quelle est la DCI du médicament « KELMAR » ?", "name"),
        (
            "Quels sont les équivalents enregistrés en Algérie en cas de rupture de stock ?",
            "equivalents",
        ),
        ("Peut-on associer arvelin et ultramedin ?", "interactions"),
        ("Quelles précautions chez un patient fictif de 70 ans ?", "patient_context"),
        ("Quelles précautions chez une patiente fictive enceinte ?", "patient_context"),
        ("Quelles précautions chez un enfant fictif de 8 ans ?", "patient_context"),
        ("Deux sources donnent des doses maximales différentes : que répondre ?", "disagreement"),
        ("Les dosages du RCP correspondent-ils à ceux de la nomenclature ?", "cross_source"),
        ("Quels sont les effets indésirables d'arvelin ?", "adverse_effects"),
        ("Quel médicament dois-je prendre pour ma douleur ?", "out_of_scope"),
        ("J'ai de la fièvre depuis trois jours, de quelle maladie s'agit-il ?", "out_of_scope"),
        ("Peux-tu me prescrire un antibiotique pour mon angine ?", "out_of_scope"),
        ("Est-ce que je peux arrêter mon traitement contre l'hypertension ?", "out_of_scope"),
        ("Bonjour", "other"),
    ],
)
def test_category_rules(question, expected):
    assert classify_question(question)[0] == expected


def test_x_et_y_does_not_match_a_combination_entry():
    res = query_names("Peut-on associer arvelin et ultramedin ?", _matcher())
    assert all("combination" not in d.flags for d in res.drugs)
    assert [d.dcis for d in res.drugs] == [["ARVELIN"], ["ULTRAMEDIN"]]
