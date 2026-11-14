import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
Q = ROOT / "eval" / "questions.jsonl"
D = ROOT / "eval" / "disagreements.csv"
REQUIRED = {
    "id",
    "level",
    "category",
    "question",
    "drugs",
    "expected_behavior",
    "expected_answer",
    "reference_passage",
    "reference_source",
    "annotation_status",
    "notes",
    "created_by",
    "created_at",
}
LEVELS = {"1", "2", "3", "trap", "out_of_scope"}


def load():
    lines = Q.read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(x) for x in lines if x.strip()]


def test_enough_questions():
    assert len(load()) >= 10


def test_required_fields():
    for rec in load():
        assert REQUIRED <= set(rec), rec.get("id")
        assert rec["question"].strip()


def test_unique_ids():
    ids = [r["id"] for r in load()]
    assert len(ids) == len(set(ids))


def test_levels_valid_and_covered():
    levels = {r["level"] for r in load()}
    assert levels <= LEVELS
    assert {"1", "2", "3", "trap", "out_of_scope"} <= levels


def test_no_invented_answers():
    for rec in load():
        if rec["annotation_status"] == "unannotated":
            assert rec["expected_answer"] is None
            assert rec["reference_passage"] is None
            assert rec["reference_source"] is None


def test_disagreements_header():
    with open(D, encoding="utf-8", newline="") as f:
        header = next(csv.reader(f))
    assert {
        "drug_dci",
        "field",
        "source_a_value",
        "source_b_value",
        "retained_source",
        "reason",
    } <= set(header)
