from pharmeazor.kg.build_brand import add_brand_edges
from pharmeazor.kg.store import GraphStore

PILOT = {"paracétamol": "confirmed", "amlodipine": "to_verify", "amoxicilline": "confirmed"}
ALLOW = [
    {"drug": "amlodipine", "dci_string": "AMLODIPINE BESILATE", "status": "include"},
    {"drug": "amoxicilline", "dci_string": "AMOXICILLINE SODIQUE", "status": "hold"},
]


def nrow(number: str, dci: str, brand: str) -> dict[str, str]:
    return {"row_number": number, "dci": dci, "brand": brand}


def make_store(with_docs: bool = True) -> GraphStore:
    store = GraphStore()
    for name, status in PILOT.items():
        store.add_node(f"drug:{name}", "Drug", name=name, pilot_status=status)
        if with_docs:
            doc = f"doc_min_{name}"
            store.add_node(doc, "Document", source_name="ministry")
            store.add_edge(doc, "DOCUMENTS", f"drug:{name}", {"doc_id": doc, "row_ref": "m 1"})
    return store


def run(rows: list[dict[str, str]], with_docs: bool = True):
    store = make_store(with_docs)
    return store, add_brand_edges(store, PILOT, rows, ALLOW)


def test_exact_dci_gives_edge_with_provenance() -> None:
    store, rep = run([nrow("205", "PARACETAMOL", "DOLYC")])
    edge = store.edges("BRAND_OF")[0]
    assert (rep.brands, rep.edges, rep.rows_exact, rep.rows_include) == (1, 1, 1, 0)
    assert (edge["src"], edge["dst"]) == ("brand:DOLYC", "drug:paracétamol")
    assert edge["provenance"]["doc_id"] == "doc_min_paracétamol"
    assert edge["provenance"]["row_ref"] == "configs/nomenclature.csv row_number=205"


def test_mixed_group_is_one_edge_and_rows_counted_once() -> None:
    store, rep = run([nrow("1107", "AMLODIPINE BESILATE", "X"), nrow("1101", "AMLODIPINE", "X")])
    edge = store.edges("BRAND_OF")[0]
    assert (rep.edges, rep.rows_exact, rep.rows_include) == (1, 1, 1)
    assert edge["provenance"]["row_ref"].endswith("row_number=1101,1107")
    assert edge["attrs"]["match_kind"] == "exact+include"
    assert edge["attrs"]["pilot_status"] == "to_verify"


def test_include_gets_edge() -> None:
    _, rep = run([nrow("5", "AMLODIPINE BESILATE", "AMLO")])
    assert (rep.edges, rep.rows_include, rep.rows_exact) == (1, 1, 0)


def test_hold_gets_no_edge() -> None:
    store, rep = run([nrow("9", "AMOXICILLINE SODIQUE", "AMOXS")])
    assert store.edges("BRAND_OF") == []
    assert rep.pending_hold == ["9"]
    assert rep.pending_by_reason()["salt_hold"] == 1


def test_hold_plus_exact_same_brand_is_strict() -> None:
    store, rep = run([nrow("1", "AMOXICILLINE", "Z"), nrow("2", "AMOXICILLINE SODIQUE", "Z")])
    assert store.edges("BRAND_OF") == []
    assert rep.pending_hold == ["1", "2"]
    assert rep.pending_brand_several_dci == []
    assert rep.pending_total == 2
    assert rep.pending_by_reason()["salt_hold"] == 2


def test_unlisted_salt_is_pending() -> None:
    store, rep = run([nrow("7", "AMLODIPINE MALEATE", "MAL")])
    assert store.edges("BRAND_OF") == []
    assert rep.pending_salt_or_combination == [("7", "salt_or_other")]
    assert rep.pending_by_reason()["outside_allowlist"] == 1


def test_combination_is_pending() -> None:
    store, rep = run([nrow("8", "PARACETAMOL + CODEINE", "COMBO")])
    assert store.edges("BRAND_OF") == []
    assert rep.pending_salt_or_combination == [("8", "possible_combination")]
    assert rep.pending_by_reason()["combination"] == 1


def test_brand_shared_with_non_pilot_dci_gets_no_edge() -> None:
    store, rep = run([nrow("1", "PARACETAMOL", "SHARED"), nrow("2", "IBUPROFENE", "SHARED")])
    assert store.edges("BRAND_OF") == []
    assert rep.pending_brand_several_dci == ["1"]
    assert rep.pending_by_reason()["multiple_dci"] == 1


def test_non_pilot_rows_are_ignored() -> None:
    _, rep = run([nrow("3", "ASPIRINE", "A")])
    assert (rep.edges, rep.pending_total, rep.brands_without_edge) == (0, 0, [])


def test_case_and_accents_are_normalised() -> None:
    _, rep = run([nrow("4", "paracetamol", "doli")])
    assert rep.edges == 1


def test_missing_ministry_document_gives_no_edge() -> None:
    store, rep = run([nrow("6", "PARACETAMOL", "B")], with_docs=False)
    assert store.edges("BRAND_OF") == []
    assert (rep.brands, rep.rows_without_ministry_doc) == (0, ["6"])


def test_rerun_adds_no_duplicate_edge() -> None:
    rows = [nrow("205", "PARACETAMOL", "DOLYC")]
    store, _ = run(rows)
    second = add_brand_edges(store, PILOT, rows, ALLOW)
    assert (second.edges, second.brands, second.edges_already_present) == (0, 0, 1)
    assert len(store.edges("BRAND_OF")) == 1


def test_report_shows_reasons_and_brands_without_edge() -> None:
    _, rep = run(
        [
            nrow("1", "PARACETAMOL", "OK"),
            nrow("2", "AMOXICILLINE SODIQUE", "H"),
            nrow("3", "PARACETAMOL + CODEINE", "C"),
            nrow("4", "AMLODIPINE MALEATE", "M"),
            nrow("5", "PARACETAMOL", "S"),
            nrow("6", "IBUPROFENE", "S"),
        ]
    )
    assert rep.pending_by_reason() == {
        "salt_hold": 1,
        "combination": 1,
        "multiple_dci": 1,
        "outside_allowlist": 1,
    }
    assert rep.brands_without_edge == ["C", "H", "M", "S"]
    assert "edges created: 1" in rep.summary()
    assert "pending rows: 4" in rep.summary()


def test_empty_dci_is_not_a_second_dci() -> None:
    store, rep = run([nrow("1", "PARACETAMOL", "E"), nrow("2", "", "E")])
    assert rep.edges == 1
    assert rep.pending_brand_several_dci == []
    ref = store.edges("BRAND_OF")[0]["provenance"]["row_ref"]
    assert ref.endswith("row_number=1")


def test_include_plus_hold_same_brand_and_drug_is_pending() -> None:
    allow = ALLOW + [{"drug": "amlodipine", "dci_string": "AMLODIPINE MESILATE", "status": "hold"}]
    store = make_store()
    rows = [nrow("1", "AMLODIPINE BESILATE", "X"), nrow("2", "AMLODIPINE MESILATE", "X")]
    rep = add_brand_edges(store, PILOT, rows, allow)
    assert store.edges("BRAND_OF") == []
    assert rep.pending_hold == ["1", "2"]


def test_hold_on_one_drug_and_exact_on_another_is_several_dci() -> None:
    store, rep = run([nrow("1", "AMOXICILLINE SODIQUE", "M"), nrow("2", "PARACETAMOL", "M")])
    assert store.edges("BRAND_OF") == []
    assert rep.pending_hold == ["1"]
    assert rep.pending_brand_several_dci == ["2"]


def test_hold_does_not_block_another_brand() -> None:
    store, rep = run([nrow("1", "AMOXICILLINE", "A"), nrow("2", "AMOXICILLINE SODIQUE", "B")])
    assert [e["src"] for e in store.edges("BRAND_OF")] == ["brand:A"]
    assert rep.pending_hold == ["2"]


def test_conflicting_allowlist_entries_hold_wins_over_include() -> None:
    allow = [
        {"drug": "amlodipine", "dci_string": "AMLODIPINE BESILATE", "status": "include"},
        {"drug": "amlodipine", "dci_string": "AMLODIPINE BESILATE", "status": "hold"},
    ]
    for entries in (allow, allow[::-1]):  # result must not depend on CSV order
        store = make_store()
        rep = add_brand_edges(store, PILOT, [nrow("1", "AMLODIPINE BESILATE", "X")], entries)
        assert store.edges("BRAND_OF") == []
        assert rep.pending_hold == ["1"]


def test_same_dci_mapped_to_different_drugs_gives_no_edge() -> None:
    allow = [
        {"drug": "amlodipine", "dci_string": "SEL COMMUN", "status": "include"},
        {"drug": "amoxicilline", "dci_string": "SEL COMMUN", "status": "include"},
    ]
    store = make_store()
    rep = add_brand_edges(store, PILOT, [nrow("1", "SEL COMMUN", "X")], allow)
    assert store.edges("BRAND_OF") == []
    assert rep.pending_by_reason()["outside_allowlist"] == 1


def test_empty_allowlist_dci_does_not_match_empty_rows() -> None:
    allow = [{"drug": "amlodipine", "dci_string": "", "status": "include"}]
    store = make_store()
    rep = add_brand_edges(store, PILOT, [nrow("1", "", "E")], allow)
    assert store.edges("BRAND_OF") == []
    assert rep.pending_total == 0
