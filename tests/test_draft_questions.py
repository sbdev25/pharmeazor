import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "draft_questions.py"
spec = importlib.util.spec_from_file_location("draft_questions", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_cut_includes_both_markers():
    assert module.cut("aa START xx END bb", "START", "END") == "START xx END"


def test_cut_without_end_goes_to_the_end():
    assert module.cut("aa START xx ", "START", None) == "START xx"


def test_cut_missing_marker_stops():
    with pytest.raises(SystemExit):
        module.cut("aa", "START", None)


def test_ministry_fields_copies_form_and_dosage():
    row = "dci: X brand: Y form: COMPRIME dosage: 5MG packaging: B/30 code: 1"
    assert module.ministry_fields(row) == "COMPRIME 5MG"


def test_ministry_fields_refuses_unknown_layout():
    with pytest.raises(SystemExit):
        module.ministry_fields("dci: X brand: Y")
