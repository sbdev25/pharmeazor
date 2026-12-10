import importlib.util
from pathlib import Path

from pharmeazor.kg.build_brand import add_brand_edges
from pharmeazor.kg.store import GraphStore

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_kg_real.py"
spec = importlib.util.spec_from_file_location("run_kg_real", SCRIPT)
assert spec and spec.loader
run_kg_real = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_kg_real)

PILOT = {"paracétamol": "confirmed"}


def make_store() -> GraphStore:
    store = GraphStore()
    store.add_node("drug:paracétamol", "Drug", name="paracétamol", pilot_status="confirmed")
    store.add_node("doc_min", "Document", source_name="ministry")
    store.add_edge(
        "doc_min", "DOCUMENTS", "drug:paracétamol", {"doc_id": "doc_min", "row_ref": "m 1"}
    )
    rows = [{"row_number": "205", "dci": "PARACETAMOL", "brand": "DOLYC"}]
    add_brand_edges(store, PILOT, rows, [])
    return store


def test_counts_by_type_and_relation() -> None:
    store = make_store()
    assert run_kg_real.count_nodes(store) == {
        "Drug": 1,
        "Document": 1,
        "Brand": 1,
        "InteractionPartner": 0,
        "other": 0,
    }
    assert run_kg_real.count_edges(store.edges()) == {"DOCUMENTS": 1, "BRAND_OF": 1}


def test_real_edges_have_wellformed_provenance() -> None:
    assert run_kg_real.provenance_problems(make_store().edges()) == []


def test_missing_provenance_is_reported() -> None:
    bad = {"rel": "X", "src": "a", "dst": "b", "provenance": {"doc_id": "d"}}
    assert run_kg_real.provenance_problems([bad]) == [bad]


def test_provenance_validation_matches_graph_store_rules() -> None:
    quote_without_page = {
        "rel": "X",
        "provenance": {"doc_id": "d", "quote": "q"},
    }
    quote_with_page = {
        "rel": "X",
        "provenance": {
            "doc_id": "d",
            "page": 0,
            "page_base": 0,
            "quote": "q",
        },
    }
    missing_page_base = {
        "rel": "X",
        "provenance": {"doc_id": "d", "page": 0, "quote": "q"},
    }
    no_quote_or_row_ref = {
        "rel": "X",
        "provenance": {"doc_id": "d"},
    }

    edges = [
        quote_without_page,
        quote_with_page,
        missing_page_base,
        no_quote_or_row_ref,
    ]

    assert run_kg_real.provenance_problems(edges) == [
        missing_page_base,
        no_quote_or_row_ref,
    ]


def test_missing_input_returns_2(tmp_path: Path) -> None:
    ghost = tmp_path / "nope.csv"
    code = run_kg_real.main(
        [
            "--pilot",
            str(ghost),
            "--nomenclature",
            str(ghost),
            "--allowlist",
            str(ghost),
            "--lookup",
            str(ghost),
            "--manifests",
            str(tmp_path),
            "--out",
            str(tmp_path / "g.json"),
        ]
    )
    assert code == 2


def test_interaction_partner_is_counted_not_other() -> None:
    store = make_store()
    store.add_node("partner:x", "InteractionPartner", name="x")
    counts = run_kg_real.count_nodes(store)
    assert counts["InteractionPartner"] == 1
    assert counts["other"] == 0


def test_unknown_type_still_goes_to_other() -> None:
    store = make_store()
    store.add_node("section:x", "Section", name="x")
    counts = run_kg_real.count_nodes(store)
    assert counts["other"] == 1
    assert counts["InteractionPartner"] == 0
