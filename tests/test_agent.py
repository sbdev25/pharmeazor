"""Tests for the orchestrator on a synthetic graph. No real drug, no model call."""

import pytest

from pharmeazor.answer import agent
from pharmeazor.kg.store import GraphStore
from pharmeazor.retrieve.base import Hit


def hit(passage_id, doc_id="d"):
    return Hit(passage_id=passage_id, doc_id=doc_id, page=1, score=1.0, text="t")


class FakeBase:
    name = "base"

    def search(self, query, k=3, *, drug=None, category=None):
        return [hit("b1"), hit("b2"), hit("b3")]


class FakeLinked:
    def __init__(self, passages):
        self.passages = passages

    def search(self, query, k=3, *, drug=None, category=None):
        return [hit(p["passage_id"], p["doc_id"]) for p in self.passages][:k]


@pytest.fixture(autouse=True)
def fake_bm25(monkeypatch):
    monkeypatch.setattr(agent, "Bm25Retriever", FakeLinked)


@pytest.fixture
def store():
    graph = GraphStore()
    graph.add_node("drug:alpha", "Drug", name="alpha")
    graph.add_node("partner:gamma", "InteractionPartner", name="gamma")
    graph.add_node("doc_a", "Document")
    ref = {"doc_id": "doc_a", "row_ref": "rows=1"}
    graph.add_edge("drug:alpha", "INTERACTS_WITH", "partner:gamma", ref)
    return graph


def test_names_are_whole_words_in_question_order(store):
    assert agent.names_in_question(store, "gamma avec alpha ?") == ["gamma", "alpha"]
    assert agent.names_in_question(store, "alphabet") == []


def test_routes():
    assert agent.choose_route(None, ["a", "b"])[0] == "graph"
    assert agent.choose_route("interactions", ["a"])[0] == "graph"
    assert agent.choose_route(None, ["a"])[0] == "retrieve"
    assert agent.choose_route("out_of_scope", ["a", "b"])[0] == "retrieve"


def test_graph_passages_are_added_and_named():
    passages = [{"passage_id": "g1", "doc_id": "doc_a"}, {"passage_id": "x", "doc_id": "z"}]
    retriever = agent.GraphRetriever(FakeBase(), passages, ["doc_a"])
    assert [h.passage_id for h in retriever.search("q", 3)] == ["g1", "b1", "b2"]
    assert retriever.name == "base+graph"


def test_without_linked_passages_the_base_is_unchanged():
    retriever = agent.GraphRetriever(FakeBase(), [], ["doc_a"])
    assert [h.passage_id for h in retriever.search("q", 3)] == ["b1", "b2", "b3"]
    assert retriever.name == "base"


def test_trace_shows_route_and_hops(store, monkeypatch):
    def fake_chain(question, retriever, detector, llm, k):
        class Result:
            trace = [{"step": "detect"}, {"step": "final"}]

        return Result()

    monkeypatch.setattr(agent, "run_chain", fake_chain)
    result, used = agent.run_agent(
        "alpha et gamma", FakeBase(), [], lambda _: (None, None), None, store
    )
    assert [s["step"] for s in result.trace] == ["detect", "route", "hop", "final"]


def test_graph_search_adds_the_resolved_names(store, monkeypatch):
    seen = []

    class Recording(FakeLinked):
        def search(self, query, k=3, *, drug=None, category=None):
            seen.append(query)
            return super().search(query, k)

    def fake_chain(question, retriever, detector, llm, k):
        retriever.search(question, k)

        class Result:
            trace = [{"step": "detect"}]

        return Result()

    monkeypatch.setattr(agent, "Bm25Retriever", Recording)
    monkeypatch.setattr(agent, "run_chain", fake_chain)
    passages = [{"passage_id": "g1", "doc_id": "doc_a"}]
    result, _ = agent.run_agent(
        "gamma et alpha", FakeBase(), passages, lambda _: (None, None), None, store
    )
    assert seen == ["gamma et alpha alpha gamma"]
    assert "hop" in [s["step"] for s in result.trace]


def test_cited_rows_come_first():
    def row(number):
        return {
            "passage_id": f"r{number}",
            "doc_id": "doc_a",
            "locator": f"csv_row={number}; source_page=1",
            "text": "t",
        }

    hop = {
        "relation": "INTERACTS_WITH",
        "provenance": {"doc_id": "doc_a", "row_ref": "x.csv data_rows=3,31 sha256_16=ab"},
    }
    pinned = agent.row_passages([hop], [row(1), row(3), row(31), row(310)])
    assert [h.passage_id for h in pinned] == ["r3", "r31"]
    retriever = agent.GraphRetriever(FakeBase(), [], [])
    retriever.pinned = pinned
    assert [h.passage_id for h in retriever.search("q", 3)] == ["r3", "r31", "b1"]


def test_brand_fact_is_given_to_the_model_and_traced(store, monkeypatch):
    store.add_node("brand:x", "Brand", name="xname")
    ref = {"doc_id": "doc_a", "row_ref": "rows=2"}
    store.add_edge("brand:x", "BRAND_OF", "drug:alpha", ref)
    asked = []

    def fake_chain(question, retriever, detector, llm, k):
        asked.append(question)

        class Result:
            trace = [{"step": "detect"}]

        return Result()

    monkeypatch.setattr(agent, "run_chain", fake_chain)
    result, _ = agent.run_agent(
        "xname et gamma", FakeBase(), [], lambda _: (None, None), None, store
    )
    assert asked == ["xname et gamma (Nomenclature : xname = alpha.)"]
    assert "graph_fact" in [s["step"] for s in result.trace]
