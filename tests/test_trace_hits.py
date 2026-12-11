"""Tests for rebuilding hits from a trace."""

from pharmeazor.app.trace_hits import trace_hits


def test_hits_follow_the_trace_order() -> None:
    passages = {i: {"passage_id": i, "doc_id": "d", "text": i} for i in ("a", "b")}
    trace = [{"step": "detect"}, {"step": "retrieve", "passages": [{"passage_id": "b"}]}]
    assert [h.text for h in trace_hits(trace, passages)] == ["b"]


def test_no_retrieval_gives_no_hits() -> None:
    assert trace_hits([{"step": "detect"}], {}) == []
