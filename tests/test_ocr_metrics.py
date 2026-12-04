# tests/test_ocr_metrics.py
"""Tests for the OCR error-rate helpers (synthetic text only)."""

import random
from pathlib import Path

import pytest

from pharmeazor.convert.ocr_metrics import (
    Alignment,
    check_alignment,
    levenshtein,
    load_ocr_text,
    load_reference,
    locate_excerpt,
    main,
    normalize,
    score_window,
)

REFERENCE = "Total 125 unites le 14 mars"


def test_normalize_collapses_whitespace_and_keeps_accents() -> None:
    assert normalize("  Pression\n  artérielle\u00a0élevée ") == ("Pression artérielle élevée")


def test_normalize_keeps_case_and_punctuation() -> None:
    assert normalize("Dose: 5 MG, soit  2,5") == "Dose: 5 MG, soit 2,5"


def test_levenshtein_known_values() -> None:
    assert levenshtein("kitten", "sitting") == 3
    assert levenshtein("", "abc") == 3
    assert levenshtein("abc", "abc") == 0


def test_locate_excerpt_finds_exact_window() -> None:
    ocr = f"bruit xx {REFERENCE} suite du texte"
    alignment = locate_excerpt(REFERENCE, ocr)
    assert alignment.window == REFERENCE
    assert ocr[alignment.start : alignment.end] == REFERENCE


def test_locate_excerpt_tolerates_an_ocr_error() -> None:
    ocr = "bruit Total 128 unites le 14 mars fin"
    alignment = locate_excerpt(REFERENCE, ocr)
    assert alignment.window == "Total 128 unites le 14 mars"


def test_perfect_ocr_scores_zero() -> None:
    result = score_window(REFERENCE, REFERENCE)
    assert result.char_errors == 0
    assert result.digit_errors == 0
    assert result.reference_digits == 5


def test_digit_error_counts_as_character_and_digit_error() -> None:
    result = score_window(REFERENCE, "Total 128 unites le 14 mars")
    assert result.char_errors == 1
    assert result.digit_errors == 1
    assert result.reference_digits == 5
    assert result.der == pytest.approx(0.2)
    assert result.cer == pytest.approx(1 / len(REFERENCE))


def test_letter_error_is_not_a_digit_error() -> None:
    result = score_window(REFERENCE, "Totol 125 unites le 14 mars")
    assert result.char_errors == 1
    assert result.digit_errors == 0


def test_reference_without_digits_is_rejected() -> None:
    with pytest.raises(ValueError, match="no digits"):
        score_window("abc", "abc")


def test_load_reference_skips_header_and_blank_lines(tmp_path: Path) -> None:
    path = tmp_path / "ref.txt"
    path.write_text("# excerpt: from a to b\n\nLigne un\nLigne deux 5\n", "utf-8")
    assert load_reference(path) == "Ligne un Ligne deux 5"


def test_load_reference_accepts_a_bom(tmp_path: Path) -> None:
    path = tmp_path / "ref.txt"
    path.write_bytes(b"\xef\xbb\xbf# header\nabc 1\n")
    assert load_reference(path) == "abc 1"


def test_load_reference_rejects_unknown_markers(tmp_path: Path) -> None:
    path = tmp_path / "ref.txt"
    path.write_text("# header\nabc [?] 1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="not implemented"):
        load_reference(path)


def test_load_reference_rejects_empty_excerpt(tmp_path: Path) -> None:
    path = tmp_path / "ref.txt"
    path.write_text("# header only\n\n", encoding="utf-8")
    with pytest.raises(ValueError, match="empty"):
        load_reference(path)


def test_load_ocr_text_removes_page_markers(tmp_path: Path) -> None:
    path = tmp_path / "ocr.txt"
    path.write_text("[[PAGE 1]]\nTotal 5\nfin\n", encoding="utf-8")
    assert load_ocr_text(path) == "Total 5 fin"


def _brute_force_best(reference: str, text: str) -> int:
    """Smallest edit distance between reference and any substring of text."""
    best = len(reference)
    for start in range(len(text) + 1):
        for end in range(start, len(text) + 1):
            best = min(best, levenshtein(reference, text[start:end]))
    return best


def test_locate_excerpt_cost_equals_brute_force_minimum() -> None:
    rng = random.Random(20261125)
    for _ in range(200):
        reference = "".join(rng.choice("ab1 ") for _ in range(rng.randint(1, 6)))
        text = "".join(rng.choice("ab1 ") for _ in range(rng.randint(0, 10)))
        alignment = locate_excerpt(reference, text)
        assert text[alignment.start : alignment.end] == alignment.window
        found = levenshtein(reference, alignment.window)
        assert found == _brute_force_best(reference, text)


def test_garbled_half_shrinks_the_window_below_the_reference_length() -> None:
    """Characterization of the Triatec failure, on synthetic text.

    Half of the reference is intact in the OCR text and half is replaced by
    characters that appear nowhere in the reference. Matching the garbage and
    calling the text missing both cost the same, so ties give the earliest
    end and the window covers only the intact half.
    """
    intact = "Total 125 unites le 14 mars, bureau ouvert de 8 h a 17 h."
    lost = "Rapport final remis au comite le 30 juin, copies en annexe."
    reference = f"{intact} {lost}"
    ocr = "#~#~#~" + intact + "#~^|" * 20 + "#~#~"
    alignment = locate_excerpt(reference, ocr)
    assert alignment.window == intact
    assert len(alignment.window) / len(reference) < 0.8
    assert levenshtein(reference, alignment.window) == len(lost) + 1


def _alignment_of_length(size: int) -> Alignment:
    return Alignment(start=0, end=size, window="x" * size)


def test_gate_accepts_lengths_inside_the_range() -> None:
    reference = "a" * 100
    for size in (80, 100, 125):
        assert check_alignment(reference, _alignment_of_length(size)) is None


def test_gate_rejects_a_window_that_is_too_short() -> None:
    problem = check_alignment("a" * 100, _alignment_of_length(79))
    assert problem is not None
    assert "0.79" in problem


def test_gate_rejects_a_window_that_is_too_long() -> None:
    problem = check_alignment("a" * 100, _alignment_of_length(126))
    assert problem is not None
    assert "1.26" in problem


def test_gate_rejects_the_garbled_half_case() -> None:
    intact = "Total 125 unites le 14 mars, bureau ouvert de 8 h a 17 h."
    lost = "Rapport final remis au comite le 30 juin, copies en annexe."
    reference = f"{intact} {lost}"
    ocr = "#~#~#~" + intact + "#~^|" * 20 + "#~#~"
    problem = check_alignment(reference, locate_excerpt(reference, ocr))
    assert problem is not None
    assert "0.49" in problem


def test_gate_accepts_a_good_alignment_even_with_an_ocr_error() -> None:
    ocr = "bruit Total 128 unites le 14 mars fin"
    alignment = locate_excerpt(REFERENCE, ocr)
    assert check_alignment(REFERENCE, alignment) is None


def test_gate_rejects_an_empty_reference() -> None:
    with pytest.raises(ValueError, match="empty"):
        check_alignment("", _alignment_of_length(5))


def test_cli_refuses_to_score_a_rejected_alignment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intact = "Total 125 unites le 14 mars, bureau ouvert de 8 h a 17 h."
    lost = "Rapport final remis au comite le 30 juin, copies en annexe."
    reference_path = tmp_path / "ref.txt"
    ocr_path = tmp_path / "ocr.txt"
    reference_path.write_text(f"# header\n{intact} {lost}\n", encoding="utf-8")
    ocr_path.write_text("#~#~#~" + intact + "#~^|" * 20 + "#~#~\n", encoding="utf-8")
    code = main(["--reference", str(reference_path), "--ocr", str(ocr_path), "--score"])
    output = capsys.readouterr().out
    assert code == 2
    assert "REJECTED" in output
    assert "character errors" not in output


def test_cli_scores_an_accepted_alignment(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    reference_path = tmp_path / "ref.txt"
    ocr_path = tmp_path / "ocr.txt"
    reference_path.write_text(f"# header\n{REFERENCE}\n", encoding="utf-8")
    ocr_path.write_text(f"bruit {REFERENCE} fin\n", encoding="utf-8")
    code = main(["--reference", str(reference_path), "--ocr", str(ocr_path), "--score"])
    output = capsys.readouterr().out
    assert code == 0
    assert "alignment length check: passed" in output
    assert "character errors: 0 out of 27" in output
    assert "digit errors: 0 out of 5" in output
