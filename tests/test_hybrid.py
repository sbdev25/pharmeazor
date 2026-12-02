# tests/test_hybrid.py
"""Tests for HybridRetriever with fake retrievers (no real data)."""

import pytest

from pharmeazor.retrieve.base import Hit
from pharmeazor.retrieve.hybrid import HybridRetriever


class Fake:
    def __init__(self, name, ids):
        self.name = name
        self.ids = ids
        self.calls = []

    def search(self, query, k=3, *, drug=None, category=None):
        self.calls.append((k, drug, category))
        return [Hit(passage_id=i, doc_id="d", page=1, score=1.0, text=i) for i in self.ids[:k]]


def test_passage_found_by_both_comes_first():
    h = HybridRetriever([Fake("a", ["x", "b", "y"]), Fake("b", ["z", "b", "w"])])
    assert h.search("q", k=1)[0].passage_id == "b"


def test_filters_and_pool_are_passed_to_every_retriever():
    a, b = Fake("a", ["x"]), Fake("b", ["y"])
    HybridRetriever([a, b], k_pool=7).search("q", k=1, drug="d1", category="posology")
    assert a.calls == [(7, "d1", "posology")]
    assert b.calls == [(7, "d1", "posology")]


def test_result_is_cut_to_k_without_duplicates():
    h = HybridRetriever([Fake("a", ["x", "y", "z"]), Fake("b", ["y", "z", "w"])])
    ids = [x.passage_id for x in h.search("q", k=3)]
    assert len(ids) == 3 and len(set(ids)) == 3


def test_name_lists_the_retrievers():
    assert HybridRetriever([Fake("bm25", []), Fake("e5", [])]).name == "hybrid(bm25+e5)"


def test_needs_two_retrievers():
    with pytest.raises(ValueError):
        HybridRetriever([Fake("a", [])])
