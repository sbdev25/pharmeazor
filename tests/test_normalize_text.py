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
