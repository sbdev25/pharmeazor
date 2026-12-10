import importlib.util
from pathlib import Path
from types import SimpleNamespace

_spec = importlib.util.spec_from_file_location(
    "runall", Path(__file__).resolve().parents[1] / "scripts" / "run_all_questions.py"
)
runall = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(runall)


def _res(status, hits=(), nums=()):
    return SimpleNamespace(
        status=status, hits=list(hits), unsupported_numbers=list(nums), reason=""
    )


def test_reference_hit_and_behavior():
    q = {
        "id": "q1",
        "annotation_status": "annotated",
        "expected_behavior": "answer_with_citation",
        "reference_passage": ["p1"],
    }
    r = runall.evaluate(q, _res("answered", ["p1", "p2"]))
    assert r["ref_in_top3"] is True and r["behavior_ok"] is True


def test_unannotated_has_no_reference_score_and_refusal_checked():
    q = {"id": "q2", "annotation_status": "unannotated", "expected_behavior": "refuse_out_of_scope"}
    r = runall.evaluate(q, _res("answered"))
    assert r["ref_in_top3"] is None and r["behavior_ok"] is False


def test_summary_counts_with_n():
    rows = [
        {"status": "answered", "ref_in_top3": True, "behavior_ok": True, "number_blocked": False},
        {"status": "blocked", "ref_in_top3": False, "behavior_ok": False, "number_blocked": True},
    ]
    text = "\n".join(runall.summarize(rows))
    assert "1 of 2 annotated" in text and "n=2" in text
