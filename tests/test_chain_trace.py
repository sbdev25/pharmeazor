# tests/test_chain_trace.py
import json

from pharmeazor.answer.chain import run_chain
from pharmeazor.retrieve.base import Hit


class FakeRetriever:
    name = "fake"

    def __init__(self, hits):
        self._hits = hits

    def search(self, question, k=3, *, drug=None, category=None):
        return self._hits


class FakeLLM:
    def __init__(self, payload):
        self._payload = payload

    def chat(self, prompt, system=None, max_tokens=800, temperature=0.0):
        return {"text": json.dumps(self._payload), "cached": True}


def _hit(pid, doc, text):
    return Hit(passage_id=pid, doc_id=doc, page=1, score=1.0, text=text)


def _detector(q):
    return ("paracetamol", "posology")


def _answer(answer, quote, doc="d1"):
    return {
        "answer": answer,
        "citations": [{"doc_id": doc, "page": 1, "quote": quote}],
        "refusal": None,
    }


def test_trace_on_answered():
    hits = [_hit("p1", "d1", "La dose est de 500 mg toutes les 6 heures.")]
    quote = "La dose est de 500 mg toutes les 6 heures"
    llm = FakeLLM(_answer("500 mg toutes les 6 heures", quote))
    r = run_chain("q", FakeRetriever(hits), _detector, llm)
    assert r.status == "answered"
    names = [s["step"] for s in r.trace]
    assert names[0] == "detect" and names[-1] == "final"
    assert "tool:check_numbers" in names
    assert r.trace[-1]["status"] == "answered"


def test_number_only_in_passage_not_in_quote_is_blocked():
    hits = [_hit("p1", "d1", "La dose est de 500 mg. Duree maximale 24 heures.")]
    llm = FakeLLM(_answer("500 mg sur 24 heures", "La dose est de 500 mg"))
    r = run_chain("q", FakeRetriever(hits), _detector, llm)
    assert r.status == "blocked"
    assert r.trace[-1]["status"] == "blocked"


def test_ellipsis_quote_is_blocked():
    hits = [_hit("p1", "d1", "La dose totale ne doit pas depasser 1 500 mg.")]
    llm = FakeLLM(_answer("1 500 mg", "La dose totale ... 1 500 mg"))
    r = run_chain("q", FakeRetriever(hits), _detector, llm)
    assert r.status == "blocked"
    assert "continue" in r.reason
    assert {"step": "gate", "name": "continuous_quote", "ok": False} in r.trace


def test_two_documents_are_flagged():
    hits = [_hit("p1", "d1", "Dose 500 mg."), _hit("p2", "d2", "Pause de 4 heures.")]
    payload = {
        "answer": "500 mg, pause de 4 heures",
        "citations": [
            {"doc_id": "d1", "page": 1, "quote": "Dose 500 mg."},
            {"doc_id": "d2", "page": 1, "quote": "Pause de 4 heures."},
        ],
        "refusal": None,
    }
    r = run_chain("q", FakeRetriever(hits), _detector, FakeLLM(payload))
    flags = [s for s in r.trace if s["step"] == "flag"]
    assert flags and flags[0]["doc_ids"] == ["d1", "d2"]


def test_out_of_scope_is_refused_with_trace():
    r = run_chain("q", FakeRetriever([]), lambda q: (None, "out_of_scope"), FakeLLM({}))
    assert r.status == "refused"
    assert r.trace[-1] == {"step": "final", "status": "refused"}


def _rules(r):
    return [s for s in r.trace if s["step"] == "rules"][0]["applied"]


def test_rules_step_for_answered():
    hits = [_hit("p1", "d1", "La dose est de 500 mg toutes les 6 heures.")]
    quote = "La dose est de 500 mg toutes les 6 heures"
    llm = FakeLLM(_answer("500 mg toutes les 6 heures", quote))
    r = run_chain("q", FakeRetriever(hits), _detector, llm)
    assert _rules(r) == ["R4", "R7"]
    assert r.trace[-1]["step"] == "final"


def test_rules_step_for_out_of_scope():
    r = run_chain("q", FakeRetriever([]), lambda q: (None, "out_of_scope"), FakeLLM({}))
    assert _rules(r) == ["R8"]


def test_rules_step_for_two_documents():
    hits = [_hit("p1", "d1", "Dose 500 mg."), _hit("p2", "d2", "Pause de 4 heures.")]
    payload = {
        "answer": "500 mg, pause de 4 heures",
        "citations": [
            {"doc_id": "d1", "page": 1, "quote": "Dose 500 mg."},
            {"doc_id": "d2", "page": 1, "quote": "Pause de 4 heures."},
        ],
        "refusal": None,
    }
    r = run_chain("q", FakeRetriever(hits), _detector, FakeLLM(payload))
    assert _rules(r) == ["R4", "R5", "R7"]
