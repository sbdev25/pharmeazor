import pytest

from pharmeazor.retrieve.base import Hit
from pharmeazor.retrieve.harness import (
    format_table,
    run_mode,
)


class FakeRetriever:
    name = "fake"

    def __init__(self):
        self.calls = []

    def search(self, query, k=3, *, drug=None, category=None):
        self.calls.append((drug, category))
        return [
            Hit(passage_id="p1", doc_id="d1", page=1, score=1.0, text="a"),
            Hit(passage_id="p2", doc_id="d1", page=2, score=0.5, text="b"),
        ]


def _q(qid, drugs, refs, category="posology"):
    return {
        "id": qid,
        "question": "fictional question",
        "drugs": drugs,
        "category": category,
        "reference_passage": refs,
    }


def test_hit_and_top1():
    r = FakeRetriever()
    rows = run_mode(r, [_q("a", ["x"], ["p2"]), _q("b", ["x"], ["zz"])], "no_filter")
    assert [row.hitk for row in rows] == [True, False]
    assert [row.hit1 for row in rows] == [False, False]


def test_no_filter_passes_no_oracle():
    r = FakeRetriever()
    run_mode(r, [_q("a", ["x"], ["p1"])], "no_filter")
    assert r.calls == [(None, None)]


def test_oracle_both_uses_annotation():
    r = FakeRetriever()
    run_mode(r, [_q("a", ["x"], ["p1"])], "oracle_both")
    assert r.calls == [("x", "posology")]


def test_multi_drug_is_not_drug_filtered():
    r = FakeRetriever()
    rows = run_mode(r, [_q("a", ["x", "y"], ["p1"])], "oracle_drug")
    assert r.calls == [(None, None)]
    assert rows[0].multi_drug


def test_detected_needs_detector():
    with pytest.raises(ValueError):
        run_mode(FakeRetriever(), [_q("a", ["x"], ["p1"])], "detected")


def test_detected_uses_callable():
    r = FakeRetriever()
    run_mode(
        r,
        [_q("a", ["x"], ["p1"])],
        "detected",
        detector=lambda text: ("det", "dosage"),
    )
    assert r.calls == [("det", "dosage")]


def test_unknown_mode_raises():
    with pytest.raises(ValueError):
        run_mode(FakeRetriever(), [], "nope")


def test_table_labels_oracle_and_n():
    r = FakeRetriever()
    qs = [_q("a", ["x"], ["p1"])]
    res = {
        "no_filter": run_mode(r, qs, "no_filter"),
        "oracle_both": run_mode(r, qs, "oracle_both"),
    }
    lines = format_table("fake", res, "development")
    assert "| no_filter | no | development | 1 | 1 of 1 |" in lines[1]
    assert "| oracle_both | yes | oracle-assisted | 1 | 1 of 1 |" in lines[2]
