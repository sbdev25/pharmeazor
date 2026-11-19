# tests/test_make_name_variants.py
import importlib.util
from pathlib import Path

import pandas as pd

spec = importlib.util.spec_from_file_location(
    "make_name_variants", Path(__file__).parents[1] / "scripts" / "make_name_variants.py"
)
mnv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mnv)

# Fictional rows (not real data). The sheet row key differs from row_number on purpose.
ROWS = [
    ("ACIDE FICTIF", "ALPHAMED"),
    ("SEL FICTIF DE LYSINE EXPRIME EN ACIDE FICTIF", "BETAMED"),
    ("SUBSTANCE UN", "GAMMADOL 200"),
    ("SUBSTANCE UN", "GAMMADOL 400"),
    ("SUBSTANCE UN", "GAMMADOL 600"),
    ("SUBSTANCE UN/SUBSTANCE DEUX", "COMBOMED"),
    ("SUBSTANCE TROIS", "DELTAMED A25"),
    ("SUBSTANCE TROIS", "DELTAMED A26"),
    ("SUBSTANCE QUATRE", "PROLAXA"),
    ("SUBSTANCE CINQ", "PROLIAX"),
    ("SUBSTANCE UN + SUBSTANCE SIX", "COMBOPLUS"),
    ("SUBSTANCE  SEPT", "SEPTIMED"),
    ("SUBSTANCE HUIT", "ABC"),
    ("SUBSTANCE TROIS", "ALPHATRI"),
    ("SUBSTANCE TROIS SEL", "ALPHATRI"),
    ("SUBSTANCE NEUF", "OMEGAMED"),
    ("SUBSTANCE NEUF SEL", "OMEGAMED"),
]
DRUGS = [
    ("1", "acide fictif"),
    ("2", "substance un"),
    ("3", "substance trois"),
    ("4", "substance sept"),
    ("5", "substance huit"),
    ("6", "substance absente"),
    ("7", "substance un / substance deux"),
    ("8", "substance neuf"),
]
ALLOWED_TYPES = {
    "brand_exact",
    "dci_exact",
    "case_accent",
    "typo_missing",
    "typo_swap",
    "typo_double",
    "typo_accent",
    "ambiguous",
    "not_found",
}


def make_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            [str(i + 1), "reg", "code", dci, brand, "COMP", "1MG", "B/1", str(100 + i)]
            for i, (dci, brand) in enumerate(ROWS)
        ],
        columns=[
            "row_number",
            "registration_number",
            "code",
            "dci",
            "brand",
            "form",
            "dosage",
            "packaging",
            "source_sheet_row",
        ],
    )


def build(monkeypatch) -> pd.DataFrame:
    monkeypatch.setattr(
        mnv, "PILOT_DCI", ["acide fictif", "substance un", "substance huit", "substance neuf"]
    )
    monkeypatch.setattr(mnv, "NOT_FOUND_NAMES", ["ZXQWRTY", "ALPHAMED"])
    return mnv.build_variants(make_df(), DRUGS)


def test_only_the_fixed_variant_types_are_used(monkeypatch):
    result = build(monkeypatch)
    assert set(result["variant_type"]) <= ALLOWED_TYPES
    assert {"brand_exact", "dci_exact", "ambiguous", "not_found"} <= set(result["variant_type"])


def test_expected_values_are_copied_exactly_from_the_nomenclature(monkeypatch):
    df = make_df()
    result = build(monkeypatch)
    for _, row in result.iterrows():
        assert set(row["expected_dci"].split(";")) <= set(df["dci"]) | {""}
        assert row["expected_brand"] == "" or row["expected_brand"] in set(df["brand"])
    spaced = result[result["variant_text"] == "SUBSTANCE  SEPT"].iloc[0]
    assert spaced["expected_dci"] == "SUBSTANCE  SEPT"


def test_both_row_keys_are_given_and_consistent(monkeypatch):
    df = make_df()
    to_sheet = dict(zip(df["row_number"], df["source_sheet_row"], strict=True))
    result = build(monkeypatch)
    for _, row in result[result["source_sheet_rows"] != ""].iterrows():
        numbers = row["row_numbers"].split(";")
        assert [to_sheet[n] for n in numbers] == row["source_sheet_rows"].split(";")


def test_dci_variants_have_no_brand_and_list_all_matching_rows(monkeypatch):
    df = make_df()
    result = build(monkeypatch)
    dci_rows = result[result["variant_type"] == "dci_exact"]
    assert len(dci_rows) > 0
    for _, row in dci_rows.iterrows():
        assert row["expected_brand"] == ""
        expected = ";".join(df.loc[df["dci"] == row["expected_dci"], "source_sheet_row"])
        assert row["source_sheet_rows"] == expected


def test_combinations_are_never_used_as_a_single_substance(monkeypatch):
    result = build(monkeypatch)
    single = result[result["variant_type"] != "ambiguous"]
    for dci in single["expected_dci"]:
        assert "/" not in dci and "+" not in dci


def test_typos_skip_short_names_and_never_give_a_real_name(monkeypatch):
    df = make_df()
    real = {mnv.norm(x) for x in list(df["brand"]) + list(df["dci"])}
    result = build(monkeypatch)
    typos = result[result["variant_type"].str.startswith("typo_")]
    assert len(typos) > 0
    assert "ABC" not in set(typos["expected_brand"])
    for _, row in typos[typos["variant_type"] != "typo_accent"].iterrows():
        assert mnv.norm(row["variant_text"]) not in real


def test_accent_typo_keeps_the_normalized_name(monkeypatch):
    rng = mnv.random.Random(1)
    new, kind = mnv.make_typo("ALPHAMED", "typo_accent", rng, set())
    assert kind == "typo_accent" and new != "ALPHAMED"
    assert mnv.norm(new) == "alphamed"


def test_ambiguous_rows_are_flagged_and_cut_on_whole_words(monkeypatch):
    df = make_df()
    result = build(monkeypatch)
    ambiguous = result[result["variant_type"] == "ambiguous"]
    row = ambiguous[ambiguous["variant_text"] == "GAMMADOL"].iloc[0]
    assert row["is_ambiguous"] == 1
    assert row["expected_dci"] == "" and row["expected_brand"] == ""
    assert row["row_numbers"] == "3;4;5"
    assert "DELTAMED" in set(ambiguous["variant_text"])
    for _, item in ambiguous.iterrows():
        variant = mnv.norm(item["variant_text"])
        for number in item["row_numbers"].split(";"):
            brand = mnv.norm(df.loc[df["row_number"] == number, "brand"].iloc[0])
            assert brand == variant or brand.startswith(variant + " ")


def test_similar_names_keep_their_own_target(monkeypatch):
    result = build(monkeypatch)
    exact = result[result["variant_type"] == "brand_exact"].set_index("variant_text")
    assert exact.loc["PROLAXA", "expected_dci"] == "SUBSTANCE QUATRE"
    assert exact.loc["PROLIAX", "expected_dci"] == "SUBSTANCE CINQ"


def test_not_found_names_are_far_from_real_names(monkeypatch):
    result = build(monkeypatch)
    missing = result[result["variant_type"] == "not_found"]
    assert list(missing["variant_text"]) == ["ZXQWRTY"]
    row = missing.iloc[0]
    assert row["expected_dci"] == "" and row["source_sheet_rows"] == ""
    assert row["is_ambiguous"] == 0 and row["in_pilot"] == 0


def test_drug_list_number_pilot_flag_and_origin(monkeypatch):
    result = build(monkeypatch)
    brand = result[
        (result["variant_type"] == "brand_exact") & (result["expected_brand"] == "ALPHAMED")
    ]
    assert list(brand["drug_list_n"]) == ["1"] and list(brand["in_pilot"]) == [1]
    other = result[result["variant_text"] == "DELTAMED A25"].iloc[0]
    assert other["drug_list_n"] == "3" and other["in_pilot"] == 0
    assert set(result[result["variant_type"] == "brand_exact"]["origin"]) == {"natural"}
    assert set(result[result["variant_type"].str.startswith("typo_")]["origin"]) == {"synthetic"}
    assert set(result[result["variant_type"] == "ambiguous"]["origin"]) == {"synthetic"}


def test_other_drugs_are_added_within_the_pilot_share_budget(monkeypatch):
    result = build(monkeypatch)
    drug = result[result["drug_list_n"] == "3"]
    assert {"brand_exact"} <= set(drug["variant_type"])
    assert set(drug["in_pilot"]) == {0}
    share = result["in_pilot"].astype(int).sum() / len(result)
    assert 0.5 <= share <= 0.8


def test_brand_rows_share_the_expected_dci(monkeypatch):
    df = make_df()
    result = build(monkeypatch)
    with_brand = result[(result["expected_brand"] != "") & (result["variant_type"] != "ambiguous")]
    assert len(with_brand) > 0
    for _, row in with_brand.iterrows():
        rows = df[df["source_sheet_row"].isin(row["source_sheet_rows"].split(";"))]
        assert set(rows["dci"]) == set(row["expected_dci"].split(";"))


def test_brand_with_several_dci_strings_is_not_preferred(monkeypatch):
    result = build(monkeypatch)
    drug = result[result["drug_list_n"] == "3"]
    assert "ALPHATRI" not in set(drug["expected_brand"])
    assert "DELTAMED A25" in set(drug["expected_brand"])


def test_brand_with_only_several_dci_strings_lists_all_of_them(monkeypatch):
    result = build(monkeypatch)
    row = result[(result["variant_text"] == "OMEGAMED") & (result["variant_type"] == "brand_exact")]
    assert list(row["expected_dci"]) == ["SUBSTANCE NEUF;SUBSTANCE NEUF SEL"]


def test_same_seed_gives_same_output(monkeypatch):
    assert build(monkeypatch).equals(build(monkeypatch))
