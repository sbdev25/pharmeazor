from pharmeazor.normalize.dictionary import classify_dci
from pharmeazor.normalize.text import normalize


def test_normalize_accents_case_spaces():
    assert normalize("  Paracétamol  ") == "PARACETAMOL"
    assert normalize("Acide  acétylsalicylique") == "ACIDE ACETYLSALICYLIQUE"


def test_classify():
    assert classify_dci("AAA", "AAA") == "exact"
    assert classify_dci("AAA", "AAA BESILATE") == "salt"
    assert classify_dci("AAA", "AAA + BBB") == "combo"
    assert classify_dci("AAA", "CCC") is None


def test_normalize_keeps_digits():
    assert normalize("Amoxicilline 500 mg") == "AMOXICILLINE 500 MG"
    assert normalize("RIFEX-150") == "RIFEX 150"


def test_normalize_keeps_plus():
    assert normalize("Paracétamol + Codéine") == "PARACETAMOL + CODEINE"
    assert normalize("a+b") == "A+B"


def test_normalize_keeps_slash():
    assert normalize("Amlodipine/valsartan") == "AMLODIPINE/VALSARTAN"


def test_normalize_empty_input():
    assert normalize("") == ""
    assert normalize("   ") == ""
    assert normalize(None) == ""
