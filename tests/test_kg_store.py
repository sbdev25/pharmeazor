from pathlib import Path

import pytest

from pharmeazor.kg.store import GraphStore, ProvenanceError

GOOD = {
    "doc_id": "d1",
    "page": 2,
    "page_base": 1,
    "quote": "text copied from the document",
}
ROW = {"doc_id": "ansm", "page": 0, "page_base": 0, "row_ref": "row 17"}
TABLE_ROW = {"doc_id": "nomenclature", "row_ref": "row_number=12"}


def make_store() -> GraphStore:
    store = GraphStore()
    store.add_node("drug:a", "Drug", name="A")
    store.add_node("brand:b", "Brand", name="B")
    store.add_node("doc:d1", "Document", source="test")
    return store


def test_edge_with_quote_provenance_is_accepted() -> None:
    store = make_store()
    store.add_edge("brand:b", "BRAND_OF", "drug:a", GOOD)
    assert len(store.edges()) == 1
    assert store.edges()[0]["provenance"] == GOOD


def test_edge_with_row_reference_and_page_zero_is_accepted() -> None:
    store = make_store()
    store.add_edge("brand:b", "BRAND_OF", "drug:a", ROW)
    assert store.edges()[0]["provenance"]["page"] == 0


def test_table_row_edge_without_page_is_accepted() -> None:
    store = make_store()
    store.add_edge("brand:b", "BRAND_OF", "drug:a", TABLE_ROW)
    assert "page" not in store.edges()[0]["provenance"]


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {},
        "d1",
        {"page": 1, "page_base": 1, "quote": "q"},
        {"doc_id": "d1"},
        {"doc_id": "d1", "quote": "   "},
        {"doc_id": "", "quote": "q"},
        {"doc_id": "d1", "quote": "q", "page": -1},
        {"doc_id": "d1", "quote": "q", "page": True},
        {"doc_id": "d1", "quote": "q", "confidence": 0.9},
        {"doc_id": "d1", "quote": "q", "page": 2},
        {"doc_id": "d1", "quote": "q", "page_base": 1},
        {"doc_id": "d1", "quote": "q", "page": 0, "page_base": 1},
        {"doc_id": "d1", "quote": "q", "page": 2, "page_base": 2},
    ],
)
def test_edge_without_valid_provenance_is_rejected(bad: object) -> None:
    store = make_store()
    with pytest.raises(ProvenanceError):
        store.add_edge("brand:b", "BRAND_OF", "drug:a", bad)  # type: ignore[arg-type]
    assert store.edges() == []


def test_unknown_relation_and_node_type_are_rejected() -> None:
    store = make_store()
    with pytest.raises(ValueError):
        store.add_edge("brand:b", "LIKES", "drug:a", GOOD)
    with pytest.raises(ValueError):
        store.add_node("x", "Banana")
    assert store.edges() == []


def test_edge_to_unknown_node_is_rejected() -> None:
    store = make_store()
    with pytest.raises(KeyError):
        store.add_edge("brand:b", "BRAND_OF", "drug:missing", GOOD)
    assert store.edges() == []


def test_node_type_conflict_is_rejected_and_same_type_updates() -> None:
    store = make_store()
    with pytest.raises(ValueError):
        store.add_node("drug:a", "Brand")
    store.add_node("drug:a", "Drug", atc="unconfirmed")
    assert store.get_node("drug:a")["attrs"] == {"name": "A", "atc": "unconfirmed"}


def test_neighbors_and_edges_of_work_in_both_directions() -> None:
    store = make_store()
    store.add_edge("brand:b", "BRAND_OF", "drug:a", GOOD)
    store.add_edge("doc:d1", "DOCUMENTS", "drug:a", ROW)
    assert store.neighbors("drug:a") == ["brand:b", "doc:d1"]
    assert store.neighbors("drug:a", "BRAND_OF") == ["brand:b"]
    assert [e["rel"] for e in store.edges_of("brand:b")] == ["BRAND_OF"]
    assert len(store.edges_of("drug:a")) == 2


def test_two_edges_between_the_same_nodes_keep_their_own_provenance() -> None:
    store = make_store()
    store.add_edge("doc:d1", "DOCUMENTS", "drug:a", GOOD)
    store.add_edge("doc:d1", "DOCUMENTS", "drug:a", ROW)
    assert [e["provenance"] for e in store.edges()] == [GOOD, ROW]


def test_edge_attributes_are_stored() -> None:
    store = make_store()
    store.add_node("drug:c", "Drug")
    store.add_edge("drug:a", "INTERACTS_WITH", "drug:c", ROW, level="level as printed")
    assert store.edges()[0]["attrs"] == {"level": "level as printed"}


def test_json_round_trip_keeps_nodes_edges_and_provenance(tmp_path: Path) -> None:
    store = make_store()
    store.add_edge("brand:b", "BRAND_OF", "drug:a", GOOD, note="é")
    store.add_edge("doc:d1", "DOCUMENTS", "drug:a", TABLE_ROW)
    target = tmp_path / "graph.json"
    store.to_json(target)
    loaded = GraphStore.from_json(target)
    assert loaded.nodes() == store.nodes()
    assert loaded.edges() == store.edges()


def test_loading_a_file_with_an_edge_without_provenance_fails(tmp_path: Path) -> None:
    target = tmp_path / "bad.json"
    target.write_text(
        '{"nodes": [{"id": "a", "type": "Drug", "attrs": {}}, {"id": "b", "type": "Brand",'
        ' "attrs": {}}], "edges": [{"src": "b", "rel": "BRAND_OF", "dst": "a",'
        ' "provenance": {}, "attrs": {}}]}',
        encoding="utf-8",
    )
    with pytest.raises(ProvenanceError):
        GraphStore.from_json(target)


def test_interaction_partner_node_type_is_accepted() -> None:
    store = GraphStore()
    store.add_node(
        "partner:x",
        "InteractionPartner",
        name="X",
        match_status="unmatched",
    )
    assert store.get_node("partner:x")["attrs"]["match_status"] == "unmatched"
