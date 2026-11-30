import json

from pharmeazor.answer.chain import run_chain
from pharmeazor.retrieve.base import Hit

HIT = Hit(
    passage_id="p1",
    doc_id="d1",
    page=2,
    score=1.0,
    text="Dose maximale : 3 g par jour chez l'adulte (texte fictif).",
)


class FakeRetriever:
    name = "fake"

    def __init__(self, hits):
        self.hits = hits

    def search(self, query, k=3, *, drug=None, category=None):
        return self.hits


class FakeLLM:
    def __init__(self, text):
        self.text = text
        self.calls = 0

    def chat(self, prompt, system=None, max_tokens=800, temperature=0.0):
        self.calls += 1
        return {"text": self.text, "cached": False, "total_tokens": 10}


def _detector(category="posology"):
    return lambda q: ("zoraxine", category)


def _reply(answer, quote, refusal=None):
    return json.dumps(
        {
            "answer": answer,
            "citations": [{"doc_id": "d1", "page": 2, "quote": quote}],
            "refusal": refusal,
        }
    )


def test_answered():
    llm = FakeLLM(_reply("La dose maximale est de 3 g par jour.", "3 g par jour"))
    r = run_chain("q ?", FakeRetriever([HIT]), _detector(), llm)
    assert r.status == "answered"
    assert r.hits == ["p1"] and r.citations


def test_out_of_scope_refused_without_llm_call():
    llm = FakeLLM("{}")
    r = run_chain("q ?", FakeRetriever([HIT]), _detector("out_of_scope"), llm)
    assert r.status == "refused" and llm.calls == 0


def test_no_hits_refused_without_llm_call():
    llm = FakeLLM("{}")
    r = run_chain("q ?", FakeRetriever([]), _detector(), llm)
    assert r.status == "refused" and llm.calls == 0


def test_unreadable_json_blocked():
    r = run_chain("q ?", FakeRetriever([HIT]), _detector(), FakeLLM("pas du json"))
    assert r.status == "blocked"


def test_model_refusal_is_kept():
    llm = FakeLLM(json.dumps({"answer": "", "citations": [], "refusal": "pas dans les passages"}))
    r = run_chain("q ?", FakeRetriever([HIT]), _detector(), llm)
    assert r.status == "refused" and r.reason == "pas dans les passages"


def test_quote_not_in_passage_blocked():
    llm = FakeLLM(_reply("La dose est de 3 g par jour.", "5 g par jour"))
    r = run_chain("q ?", FakeRetriever([HIT]), _detector(), llm)
    assert r.status == "blocked"


def test_number_not_in_passage_blocked():
    llm = FakeLLM(_reply("La dose maximale est de 9 g par jour.", "3 g par jour"))
    r = run_chain("q ?", FakeRetriever([HIT]), _detector(), llm)
    assert r.status == "blocked"
    assert r.unsupported_numbers


def test_chat_gets_larger_output_budget():
    seen = {}

    class RecordingLLM(FakeLLM):
        def chat(self, prompt, system=None, max_tokens=800, temperature=0.0):
            seen["max_tokens"] = max_tokens
            return super().chat(prompt, system, max_tokens, temperature)

    llm = RecordingLLM(_reply("La dose maximale est de 3 g par jour.", "3 g par jour"))
    run_chain("q ?", FakeRetriever([HIT]), _detector(), llm)
    assert seen["max_tokens"] == 1500
