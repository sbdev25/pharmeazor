import csv
import io

from pharmeazor.retrieve.passages import ansm_passages, ministry_passages


def _csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()


ANSM_HEADER = [
    "drug_a",
    "drug_a_note",
    "drug_b",
    "level_raw",
    "level",
    "description",
    "source_page",
    "version",
    "version_note",
    "source_url",
    "downloaded_at",
]


def test_ansm_multiline_description_is_kept_verbatim():
    desc = "First line.\nSecond line, 12.5 mg."
    text = _csv(
        ANSM_HEADER,
        [
            ["AAA", "", "BBB", "Precaution d'emploi", "x", desc, "2", "15 Sept 2023", "", "u", "d"],
        ],
    )
    result = ansm_passages(text, "doc_x")
    assert len(result) == 1
    assert f"description: {desc}" in result[0].text
    assert "version=15 Sept 2023" in result[0].locator
    assert "source_page=2 (0-based)" in result[0].locator


def test_ansm_missing_level_is_not_filled():
    text = _csv(
        ANSM_HEADER,
        [
            ["AAA", "", "BBB", "", "", "Some text.", "19", "15 Sept 2023", "", "u", "d"],
        ],
    )
    result = ansm_passages(text, "doc_x")
    assert "level:" not in result[0].text


def test_ansm_one_passage_per_row_with_unique_ids():
    rows = [[f"A{i}", "", "B", "L", "l", "d", "1", "v", "", "u", "d"] for i in range(5)]
    result = ansm_passages(_csv(ANSM_HEADER, rows), "doc_x")
    assert len(result) == 5
    assert len({p.passage_id for p in result}) == 5


def test_ministry_row_passage_skips_provenance_columns():
    header = ["row_number", "dci", "brand", "dosage", "source_file", "source_sha256"]
    text = _csv(header, [["7", "paracetamol", "TESTBRAND", "500 mg", "f.xlsx", "abc"]])
    result = ministry_passages(text, "doc_m")
    assert len(result) == 1
    assert "brand: TESTBRAND" in result[0].text
    assert "dosage: 500 mg" in result[0].text
    assert "abc" not in result[0].text
    assert result[0].kind == "nomenclature_row"
    assert result[0].locator.endswith("row_number=7")


def test_split_text_keeps_every_character_and_respects_limit():
    from pharmeazor.retrieve.passages import _split_text

    text = "Para one 500 mg.\n\n" + "\n".join(f"Line {i} 12.5 mg" for i in range(200))
    parts = _split_text(text, limit=300)
    assert all(len(p) <= 300 for p in parts)
    joined = " ".join(parts)
    for i in range(200):
        assert f"Line {i} 12.5 mg" in joined
    assert "Para one 500 mg." in joined


def test_split_text_empty_gives_nothing():
    from pharmeazor.retrieve.passages import _split_text

    assert _split_text("  \n\n \n") == []
