"""Tests for graph_lookup on a synthetic graph. No real drug or brand."""

import pytest

from pharmeazor.kg.lookup import NO_INTERACTION, NOT_FOUND, graph_lookup
from pharmeazor.kg.store import GraphStore

REF = {"doc_id": "doc_a", "row_ref": "rows=1"}


@pytest.fixture
def store():
    graph = GraphStore()
    graph.add_node("drug:alpha", "Drug", name="alpha")
    graph.add_node("drug:beta", "Drug", name="beta")
    graph.add_node("brand:X", "Brand", name="Xname")
    graph.add_node("partner:GAMMA", "InteractionPartner", name="gamma")
    graph.add_node("doc_a", "Document", source_name="test")
    graph.add_edge("brand:X", "BRAND_OF", "drug:alpha", REF)
    graph.add_edge("doc_a", "DOCUMENTS", "drug:alpha", REF)
    graph.add_edge("drug:alpha", "INTERACTS_WITH", "partner:GAMMA", REF, level="L1")
    return graph


def relations(result):
    return [hop["relation"] for hop in result.hops]


def test_brand_leads_to_drug_documents_and_interactions(store):
    result = graph_lookup(store, "xname")
    assert result.drugs == ["alpha"]
    assert relations(result) == ["BRAND_OF", "DOCUMENTS", "INTERACTS_WITH"]
    assert result.doc_ids == ["doc_a"]


def test_every_hop_has_the_contract_shape(store):
    for hop in graph_lookup(store, "alpha").hops:
        assert hop["step"] == "hop"
        assert hop["from"] and hop["to"]
        assert hop["provenance"]["doc_id"] and hop["provenance"]["row_ref"]


def test_pair_query_keeps_only_that_partner(store):
    result = graph_lookup(store, "alpha", "gamma")
    assert result.hops[-1]["to"] == "gamma"
    assert result.hops[-1]["attrs"] == {"level": "L1"}
    assert result.notes == []


def test_missing_interaction_is_not_called_safe(store):
    result = graph_lookup(store, "alpha", "delta")
    assert "INTERACTS_WITH" not in relations(result)
    assert result.notes == [NO_INTERACTION]


def test_unknown_name_gives_no_hop(store):
    result = graph_lookup(store, "alph")
    assert (result.found, result.hops, result.notes) == (False, [], [NOT_FOUND])
