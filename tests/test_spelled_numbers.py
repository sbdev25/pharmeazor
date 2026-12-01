import pytest

from src.pharmeazor.verify.number_check import check_numbers


def test_word_vs_wrong_digit_blocked():
    assert not check_numbers("quarante mg", ["10 mg"]).ok


def test_word_vs_right_digit_passes():
    assert check_numbers("quarante mg", ["40 mg"]).ok


def test_compound_passes():
    assert check_numbers("vingt-quatre heures", ["24 heures"]).ok


def test_compound_never_becomes_range():
    assert not check_numbers("vingt-quatre heures", ["20-4 heures"]).ok


def test_number_word_without_unit_ignored():
    assert check_numbers("les deux medicaments", ["les medicaments"]).ok


def test_range_converted():
    assert check_numbers("deux a trois fois", ["2 a 3 fois"]).ok
    assert not check_numbers("deux a trois fois", ["2 a 4 fois"]).ok


def test_unmapped_word_next_to_unit_fails_closed():
    r = check_numbers("septante mg", ["70 mg"])
    assert not r.ok and r.unsupported


def test_unparseable_compound_blocked():
    r = check_numbers("vingt-vingt heures", ["20 heures"])
    assert not r.ok and "vingt-vingt" in r.unsupported[0]


def test_compound_with_unknown_part_blocked():
    assert not check_numbers("vingt-foo heures", ["20 heures"]).ok


@pytest.mark.parametrize(
    "w,n",
    [
        ("seize", 16),
        ("cinquante", 50),
        ("soixante", 60),
        ("cent", 100),
        ("mille", 1000),
        ("quatre-vingt-dix-sept", 97),
        ("trois cents", 300),
    ],
)
def test_extended_words(w, n):
    assert check_numbers(f"{w} mg", [f"{n} mg"]).ok


@pytest.mark.parametrize(
    ("phrase", "right"),
    [
        ("soixante-dix mg", "70 mg"),
        ("quatre-vingts mg", "80 mg"),
        ("quatre-vingt-dix mg", "90 mg"),
        ("vingt et un mg", "21 mg"),
        ("cinq cents mg", "500 mg"),
        ("deux mille mg", "2000 mg"),
        ("mille cinq cents mg", "1500 mg"),
    ],
)
def test_m1_cases_pass_with_right_number(phrase, right):
    assert check_numbers(f"Prendre {phrase} par jour.", [f"Dose: {right} par jour."]).ok


@pytest.mark.parametrize(
    ("phrase", "wrong"),
    [
        ("soixante-dix mg", "7 mg"),
        ("soixante-dix mg", "60 mg"),
        ("quatre-vingts mg", "4 mg"),
        ("quatre-vingts mg", "20 mg"),
        ("quatre-vingt-dix mg", "4 mg"),
        ("quatre-vingt-dix mg", "80 mg"),
        ("vingt et un mg", "20 mg"),
        ("vingt et un mg", "1 mg"),
        ("cinq cents mg", "5 mg"),
        ("cinq cents mg", "100 mg"),
        ("deux mille mg", "2 mg"),
        ("deux mille mg", "1000 mg"),
        ("mille cinq cents mg", "1000 mg"),
        ("mille cinq cents mg", "500 mg"),
    ],
)
def test_m1_cases_blocked_with_wrong_number(phrase, wrong):
    assert not check_numbers(f"Prendre {phrase} par jour.", [f"Dose: {wrong} par jour."]).ok
