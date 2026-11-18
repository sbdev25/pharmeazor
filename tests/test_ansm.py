import csv
import io
import re
from pathlib import Path

import pymupdf
import pytest

from pharmeazor.convert import ansm as _ansm
from pharmeazor.convert.ansm import (
    CSV_COLUMNS,
    DEFAULT_VERSION,
    AnsmError,
    rows_to_csv_text,
)
from pharmeazor.convert.ansm_cli import main as cli_main

# Fictional provenance, added to every call so older tests stay unchanged.
_SRC = {"source_url": "https://example.invalid/fictional.pdf", "downloaded_at": "2026-01-01"}


def parse_ansm_pages(pages, **kwargs):  # type: ignore[no-untyped-def]
    return _ansm.parse_ansm_pages(pages, **{**_SRC, **kwargs})


def parse_ansm_tagged_pages(pages, **kwargs):  # type: ignore[no-untyped-def]
    return _ansm.parse_ansm_tagged_pages(pages, **{**_SRC, **kwargs})


def parse_ansm_pdf(path, **kwargs):  # type: ignore[no-untyped-def]
    return _ansm.parse_ansm_pdf(path, **{**_SRC, **kwargs})


PAGE_COVER = "THESAURUS\nDES INTERACTIONS M\u00c9DICAMENTEUSES \nSEPTEMBRE 2023\n"
PAGE_BLANK = " \n"
PAGE_2 = (
    "2\n"
    "ZORAXINE\n"
    "Voir aussi : kaltrines - m\u00e9dicaments fictifs\n"
    "+ KALTRIMEX\n"
    "Association DECONSEILLEE\n"
    " \n"
    "Risque d\u2019augmentation des concentrations de \n"
    "la zoraxine,  pendant 7 jours.\n"
    "+ PLUMBEX\n"
    "Pr\u00e9caution d'emploi\n"
    "Contr\u00f4le plus fr\u00e9quent. Adaptation de la dose \u00e0 300 mg/j \n"
    "tous les 4 jours.\n"
    "QUALIPRAM\n"
    "+ ZELTOFEN\n"
    "CONTRE-INDICATION\n"
    "Pas d'association.\n"
    "+ LUMIDOL\n"
    "Pr\u00e9caution d'emploi\n"
    "Surveiller la somnolence, notamment \n"
)
PAGE_3 = (
    "3\n"
    "chez le sujet \u00e2g\u00e9 (65 ans).\n"
    "+ ORBITAL\n"
    "ASDEC - PE\n"
    "Association d\u00e9conseill\u00e9e:\n"
    "- avec le zoraxine\n"
    "Pr\u00e9caution d'emploi :\n"
    "- avec les autres\n"
    "D\u00e9buter \u00e0 5 mg.\n"
    "+ SUBSTANCES FICTIVES \u00c0 ABSORPTION R\u00c9DUITE ET \n"
    "ADSORBANTS\n"
    "A prendre en compte\n"
    "Risque faible.\n"
    "+ MEDICAMENTS TESTS\n"
    "Il convient de prendre en compte le risque.\n"
    "(exempleA, exempleB)\n"
    "FAMILLE TEST\n"
    "(zoraxine, kaltrimex)\n"
    "+ DERNIER\n"
    "CONTRE-INDICATION\n"
    "Aucune.\n"
)
PAGES = [PAGE_COVER, PAGE_BLANK, PAGE_2, PAGE_3]


def test_rows_structure() -> None:
    rows, _ = parse_ansm_pages(PAGES)
    assert len(rows) == 8
    assert [(r.drug_a, r.drug_b) for r in rows] == [
        ("ZORAXINE", "KALTRIMEX"),
        ("ZORAXINE", "PLUMBEX"),
        ("QUALIPRAM", "ZELTOFEN"),
        ("QUALIPRAM", "LUMIDOL"),
        ("QUALIPRAM", "ORBITAL"),
        ("QUALIPRAM", "SUBSTANCES FICTIVES \u00c0 ABSORPTION R\u00c9DUITE ET ADSORBANTS"),
        ("QUALIPRAM", "MEDICAMENTS TESTS"),
        ("FAMILLE TEST", "DERNIER"),
    ]
    assert [r.source_page for r in rows] == [2, 2, 2, 2, 3, 3, 3, 3]


def test_original_text_preserved() -> None:
    rows, _ = parse_ansm_pages(PAGES)
    assert rows[0].description == (
        "Risque d\u2019augmentation des concentrations de\n" "la zoraxine,  pendant 7 jours."
    )
    assert rows[1].description == (
        "Contr\u00f4le plus fr\u00e9quent. Adaptation de la dose \u00e0 300 mg/j\n"
        "tous les 4 jours."
    )
    assert rows[3].description == (
        "Surveiller la somnolence, notamment\nchez le sujet \u00e2g\u00e9 (65 ans)."
    )
    assert rows[4].description == (
        "Association d\u00e9conseill\u00e9e:\n"
        "- avec le zoraxine\n"
        "Pr\u00e9caution d'emploi :\n"
        "- avec les autres\n"
        "D\u00e9buter \u00e0 5 mg."
    )
    assert rows[6].description == (
        "Il convient de prendre en compte le risque.\n(exempleA, exempleB)"
    )


def test_digits_unchanged_and_page_numbers_not_leaked() -> None:
    rows, _ = parse_ansm_pages(PAGES)
    digits = re.findall(r"\d+", "\n".join(r.description for r in rows))
    assert digits == ["7", "300", "4", "65", "5"]


def test_heading_notes_kept_verbatim() -> None:
    rows, _ = parse_ansm_pages(PAGES)
    assert rows[0].drug_a_note == "Voir aussi : kaltrines - m\u00e9dicaments fictifs"
    assert rows[1].drug_a_note == rows[0].drug_a_note
    assert rows[2].drug_a_note == ""
    assert rows[7].drug_a_note == "(zoraxine, kaltrimex)"


def test_levels_and_report() -> None:
    rows, report = parse_ansm_pages(PAGES)
    assert [r.level_raw for r in rows] == [
        "Association DECONSEILLEE",
        "Pr\u00e9caution d'emploi",
        "CONTRE-INDICATION",
        "Pr\u00e9caution d'emploi",
        "ASDEC - PE",
        "A prendre en compte",
        "",
        "CONTRE-INDICATION",
    ]
    assert rows[4].level == ""
    assert rows[6].level == ""
    assert report.n_rows == 8
    assert report.n_headings == 3
    assert report.n_level_simple == 6
    assert report.n_level_composite == 1
    assert report.n_level_missing == 1
    assert [b.drug_b for b in report.composite_blocks] == ["ORBITAL"]
    assert [b.drug_b for b in report.missing_level_blocks] == ["MEDICAMENTS TESTS"]
    assert report.empty_description_blocks == []
    assert report.no_heading_blocks == []
    assert report.suspect_caps_lines == []
    assert len(report.orphan_lines) == 3
    assert [page for page, _ in report.unexpected_first_lines] == [0, 1]


@pytest.mark.parametrize(
    ("raw", "label"),
    [
        ("CONTRE-INDICATION", "contre-indication"),
        ("Association DECONSEILLEE", "association d\u00e9conseill\u00e9e"),
        ("Pr\u00e9caution d'emploi", "pr\u00e9caution d'emploi"),
        ("A prendre en compte", "\u00e0 prendre en compte"),
    ],
)
def test_simple_levels_recognized(raw: str, label: str) -> None:
    rows, report = parse_ansm_pages([f"0\nHEAD\n+ B\n{raw}\nTexte.\n"])
    assert rows[0].level_raw == raw
    assert rows[0].level == label
    assert report.n_level_simple == 1


@pytest.mark.parametrize("raw", ["ASDEC - PE", "CI - ASDEC", "CI - ASDEC - APEC"])
def test_composite_levels_kept_raw(raw: str) -> None:
    rows, report = parse_ansm_pages([f"0\nHEAD\n+ B\n{raw}\nTexte.\n"])
    assert rows[0].level_raw == raw
    assert rows[0].level == ""
    assert report.n_level_composite == 1


def test_block_without_heading_is_reported() -> None:
    rows, report = parse_ansm_pages(["0\n+ ALPHA\nCONTRE-INDICATION\nTexte.\n"])
    assert rows[0].drug_a == ""
    assert len(report.no_heading_blocks) == 1


def test_suspect_caps_line_reported_and_kept() -> None:
    pages = ["0\nHEAD\n+ B\nCONTRE-INDICATION\nTexte.\nLIGNE SEULE\nSuite.\n"]
    rows, report = parse_ansm_pages(pages)
    assert rows[0].description == "Texte.\nLIGNE SEULE\nSuite."
    assert report.suspect_caps_lines == [(0, "LIGNE SEULE")]


def test_empty_description_reported() -> None:
    rows, report = parse_ansm_pages(["0\nHEAD\n+ B\nCONTRE-INDICATION\n"])
    assert rows[0].description == ""
    assert len(report.empty_description_blocks) == 1


def test_version_fields() -> None:
    default_rows, _ = parse_ansm_pages(PAGES)
    assert default_rows[0].version == "15 Sept 2023"
    assert default_rows[0].version_note == ""
    rows, _ = parse_ansm_pages(PAGES, version_note="audit 2023-09-15")
    assert rows[0].version_note == "audit 2023-09-15"


def test_deterministic() -> None:
    first_rows, first_report = parse_ansm_pages(PAGES)
    second_rows, second_report = parse_ansm_pages(PAGES)
    assert first_rows == second_rows
    assert first_report == second_report
    assert rows_to_csv_text(first_rows) == rows_to_csv_text(second_rows)


def test_csv_round_trip() -> None:
    rows, _ = parse_ansm_pages(PAGES)
    text = rows_to_csv_text(rows)
    reader = csv.DictReader(io.StringIO(text, newline=""))
    assert tuple(reader.fieldnames or ()) == CSV_COLUMNS
    parsed = list(reader)
    assert len(parsed) == len(rows)
    for original, back in zip(rows, parsed, strict=True):
        assert back["description"] == original.description
        assert back["drug_b"] == original.drug_b
        assert back["level_raw"] == original.level_raw
        assert back["source_page"] == str(original.source_page)


def test_missing_pdf_raises(tmp_path: Path) -> None:
    with pytest.raises(AnsmError):
        parse_ansm_pdf(tmp_path / "nope.pdf")


# ---------------------------------------------------------------------------
# Font-based headings (tagged lines). Fictional data only.
# ---------------------------------------------------------------------------


def _page(*items: str | tuple[str, bool]) -> list[tuple[str, bool]]:
    """Build one tagged page: a plain string is a normal line, not a heading."""
    return [(item, False) if isinstance(item, str) else item for item in items]


TAGGED_PAGES = [
    _page("THESAURUS", "DES INTERACTIONS M\u00c9DICAMENTEUSES ", "SEPTEMBRE 2023"),
    _page(" "),
    _page(
        "2",
        ("ZORAXINE", True),
        "Voir aussi : kaltrines - m\u00e9dicaments ",
        "fictifs sans suite...)",
        "+ KALTRIMEX",
        "Association DECONSEILLEE",
        "Risque de 7 jours.",
        ("FAMILLE TEST", True),
        "Plusieurs substances fictives sont impliqu\u00e9es. Dose de 12 mg.",
        "(zoraxine, kaltrimex, ",
        "plumbex)",
        "+ PLUMBEX",
        "Pr\u00e9caution d'emploi",
        "Contr\u00f4le de l'ECG.",
        "CHAMP DE TEST",
        "Suite 4 fois.",
    ),
    _page("3", "+ LUMIDOL", "CONTRE-INDICATION", "Aucune."),
]


def test_tagged_rows_and_notes() -> None:
    rows, _ = parse_ansm_tagged_pages(TAGGED_PAGES)
    assert [(r.drug_a, r.drug_b) for r in rows] == [
        ("ZORAXINE", "KALTRIMEX"),
        ("FAMILLE TEST", "PLUMBEX"),
        ("FAMILLE TEST", "LUMIDOL"),
    ]
    assert [r.source_page for r in rows] == [2, 2, 3]
    assert rows[0].drug_a_note == (
        "Voir aussi : kaltrines - m\u00e9dicaments\nfictifs sans suite...)"
    )
    assert rows[1].drug_a_note == (
        "Plusieurs substances fictives sont impliqu\u00e9es. Dose de 12 mg.\n"
        "(zoraxine, kaltrimex,\n"
        "plumbex)"
    )
    assert rows[2].drug_a_note == rows[1].drug_a_note


def test_tagged_text_preserved_and_digits_unchanged() -> None:
    rows, _ = parse_ansm_tagged_pages(TAGGED_PAGES)
    assert rows[0].description == "Risque de 7 jours."
    assert rows[1].description == "Contr\u00f4le de l'ECG.\nCHAMP DE TEST\nSuite 4 fois."
    assert rows[2].description == "Aucune."
    description_digits = re.findall(r"\d+", "\n".join(r.description for r in rows))
    assert description_digits == ["7", "4"]
    note_digits = re.findall(r"\d+", "\n".join(r.drug_a_note for r in rows))
    assert note_digits == ["12", "12"]


def test_tagged_report() -> None:
    rows, report = parse_ansm_tagged_pages(TAGGED_PAGES)
    assert report.heading_source == "font"
    assert report.n_rows == len(rows) == 3
    assert report.n_headings == 2
    assert report.n_level_simple == 3
    assert report.n_level_composite == 0
    assert report.n_level_missing == 0
    assert report.no_heading_blocks == []
    assert report.suspect_caps_lines == [(2, "CHAMP DE TEST")]
    assert len(report.orphan_lines) == 3
    assert [page for page, _ in report.unexpected_first_lines] == [0, 1]
    assert report.adjacent_heading_lines == []
    assert report.heading_not_caps == []
    assert report.plain_text_mismatch_pages == []


def test_tagged_deterministic() -> None:
    first_rows, first_report = parse_ansm_tagged_pages(TAGGED_PAGES)
    second_rows, second_report = parse_ansm_tagged_pages(TAGGED_PAGES)
    assert first_rows == second_rows
    assert first_report == second_report
    assert rows_to_csv_text(first_rows) == rows_to_csv_text(second_rows)


def test_adjacent_heading_lines_joined_when_first_ends_with_space() -> None:
    pages = [
        _page(
            "0",
            ("GRANDE FAMILLE ", True),
            ("FICTIVE", True),
            "+ B",
            "CONTRE-INDICATION",
            "Texte.",
        )
    ]
    rows, report = parse_ansm_tagged_pages(pages)
    assert rows[0].drug_a == "GRANDE FAMILLE FICTIVE"
    assert report.n_headings == 1
    assert report.adjacent_heading_lines == [(0, "FICTIVE")]


def test_adjacent_heading_lines_not_joined_otherwise() -> None:
    pages = [
        _page(
            "0",
            ("ALPHA", True),
            ("BETA", True),
            "+ B",
            "CONTRE-INDICATION",
            "Texte.",
        )
    ]
    rows, report = parse_ansm_tagged_pages(pages)
    assert rows[0].drug_a == "BETA"
    assert report.n_headings == 2
    assert report.adjacent_heading_lines == [(0, "BETA")]


def test_heading_not_all_caps_is_reported() -> None:
    pages = [_page("0", ("Zoraxine", True), "+ B", "CONTRE-INDICATION", "Texte.")]
    rows, report = parse_ansm_tagged_pages(pages)
    assert rows[0].drug_a == "Zoraxine"
    assert report.heading_not_caps == [(0, "Zoraxine")]


def test_text_mode_reports_text_heading_source() -> None:
    _, report = parse_ansm_pages(PAGES)
    assert report.heading_source == "text"


def test_pdf_headings_come_from_font_size(tmp_path: Path) -> None:
    path = tmp_path / "fake.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page()
        for y, size, text in [
            (60, 8, "0"),
            (90, 10, "ZORAXINE"),
            (120, 8, "+ KALTRIMEX"),
            (150, 7, "CONTRE-INDICATION"),
            (180, 7, "Texte de 5 jours."),
        ]:
            page.insert_text((72, y), text, fontsize=size)
        doc.save(str(path))
    rows, report = parse_ansm_pdf(path)
    assert len(rows) == 1
    assert rows[0].drug_a == "ZORAXINE"
    assert rows[0].drug_b == "KALTRIMEX"
    assert rows[0].level == "contre-indication"
    assert rows[0].description == "Texte de 5 jours."
    assert report.heading_source == "font"
    assert report.plain_text_mismatch_pages == []
    assert report.unexpected_first_lines == []


# ---------------------------------------------------------------------------
# Front matter and two-line headings. Fictional data only.
# ---------------------------------------------------------------------------


def test_front_matter_size10_text_is_reported_not_merged() -> None:
    pages = [
        _page("THESAURUS", "SEPTEMBRE 2023"),
        _page(
            " ",
            ("15 septembre 2023 ", True),
            ("INTRODUCTION FICTIVE ", True),
            ("Texte de 3 lignes.", True),
        ),
        _page("2", ("ZORAXINE", True), "+ B", "CONTRE-INDICATION", "Texte."),
    ]
    rows, report = parse_ansm_tagged_pages(pages)
    assert len(rows) == 1
    assert rows[0].drug_a == "ZORAXINE"
    assert rows[0].drug_a_note == ""
    assert report.front_matter_pages == [0, 1]
    assert report.n_headings == 1
    assert report.adjacent_heading_lines == []
    assert report.heading_not_caps == []
    assert report.orphan_lines == [
        (0, "THESAURUS"),
        (0, "SEPTEMBRE 2023"),
        (1, "15 septembre 2023 "),
        (1, "INTRODUCTION FICTIVE "),
        (1, "Texte de 3 lignes."),
    ]


def test_all_pages_front_matter_when_no_plus_line() -> None:
    pages = [_page("0", ("ZORAXINE", True), "Texte.")]
    rows, report = parse_ansm_tagged_pages(pages)
    assert rows == []
    assert report.front_matter_pages == [0]
    assert report.n_headings == 0
    assert report.orphan_lines == [(0, "ZORAXINE"), (0, "Texte.")]


def test_two_line_heading_followed_by_member_list() -> None:
    pages = [
        _page(
            "0",
            ("GROUPE FICTIF A ABSORPTION ET ", True),
            ("ADSORBANTS", True),
            "(zoraxine, kaltrimex, ",
            "plumbex)",
            "+ B",
            "CONTRE-INDICATION",
            "Texte.",
        )
    ]
    rows, report = parse_ansm_tagged_pages(pages)
    assert rows[0].drug_a == "GROUPE FICTIF A ABSORPTION ET ADSORBANTS"
    assert rows[0].drug_a_note == "(zoraxine, kaltrimex,\nplumbex)"
    assert report.n_headings == 1
    assert report.adjacent_heading_lines == [(0, "ADSORBANTS")]
    assert report.front_matter_pages == []


def test_description_without_final_punctuation_is_reported() -> None:
    pages = ["0\nHEAD\n+ B\nCONTRE-INDICATION\nTexte coupe de la\n"]
    rows, report = parse_ansm_pages(pages)
    assert rows[0].description == "Texte coupe de la"
    assert [b.drug_b for b in report.unfinished_description_blocks] == ["B"]


# ---------------------------------------------------------------------------
# Provenance columns and CLI. Fictional data only.
# ---------------------------------------------------------------------------


def test_default_version_string() -> None:
    assert DEFAULT_VERSION == "15 Sept 2023"


def test_source_url_and_date_on_every_row() -> None:
    rows, _ = parse_ansm_pages(PAGES)
    assert all(r.source_url == _SRC["source_url"] for r in rows)
    assert all(r.downloaded_at == _SRC["downloaded_at"] for r in rows)
    assert CSV_COLUMNS[-2:] == ("source_url", "downloaded_at")
    parsed = list(csv.DictReader(io.StringIO(rows_to_csv_text(rows), newline="")))
    assert {p["source_url"] for p in parsed} == {_SRC["source_url"]}
    assert {p["downloaded_at"] for p in parsed} == {_SRC["downloaded_at"]}


def test_provenance_is_required() -> None:
    with pytest.raises(TypeError):
        _ansm.parse_ansm_pages(PAGES)  # type: ignore[call-arg]
    with pytest.raises(ValueError):
        parse_ansm_pages(PAGES, source_url="")
    with pytest.raises(ValueError):
        parse_ansm_pages(PAGES, downloaded_at="  ")


def _make_fake_pdf(path: Path) -> None:
    with pymupdf.open() as doc:
        page = doc.new_page()
        for y, size, text in [
            (60, 8, "0"),
            (90, 10, "ZORAXINE"),
            (120, 8, "+ KALTRIMEX"),
            (150, 7, "CONTRE-INDICATION"),
            (180, 7, "Texte de 5 jours."),
        ]:
            page.insert_text((72, y), text, fontsize=size)
        doc.save(str(path))


def test_cli_writes_csv(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = tmp_path / "fake.pdf"
    out = tmp_path / "out.csv"
    _make_fake_pdf(pdf)
    code = cli_main(
        [
            "--pdf", str(pdf),
            "--out", str(out),
            "--source-url", "https://example.invalid/x.pdf",
            "--downloaded-at", "2026-01-01",
        ]
    )  # fmt: skip
    assert code == 0
    assert "rows: 1" in capsys.readouterr().out
    parsed = list(csv.DictReader(out.open(encoding="utf-8-sig", newline="")))
    assert parsed[0]["source_url"] == "https://example.invalid/x.pdf"
    assert parsed[0]["downloaded_at"] == "2026-01-01"
    assert parsed[0]["version"] == "15 Sept 2023"


def test_cli_rejects_bad_date(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        cli_main(
            ["--pdf", "a.pdf", "--out", str(tmp_path / "o.csv"),
             "--source-url", "u", "--downloaded-at", "today"]
        )  # fmt: skip


def test_cli_refuses_to_write_inside_git_tree(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    code = cli_main(
        ["--pdf", "a.pdf", "--out", str(tmp_path / "o.csv"),
         "--source-url", "u", "--downloaded-at", "2026-01-01"]
    )  # fmt: skip
    assert code == 2
    assert not (tmp_path / "o.csv").exists()


def test_cli_missing_pdf_returns_error(tmp_path: Path) -> None:
    code = cli_main(
        ["--pdf", str(tmp_path / "nope.pdf"), "--out", str(tmp_path / "o.csv"),
         "--source-url", "u", "--downloaded-at", "2026-01-01"]
    )  # fmt: skip
    assert code == 1
