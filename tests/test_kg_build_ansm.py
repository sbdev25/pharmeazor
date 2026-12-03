from pharmeazor.kg.build_ansm import add_ansm_edges
from pharmeazor.kg.store import GraphStore

PILOT = {"paracétamol": "confirmed", "ramipril": "confirmed", "amlodipine": "to_verify"}


def row(
    a: str, b: str, level: str, raw: str, page: str = "3", version: str = "v1"
) -> dict[str, str]:
    return {
        "drug_a": a,
        "drug_a_note": "",
        "drug_b": b,
        "level_raw": raw,
        "level": level,
        "description": "first line\nsecond line",
        "source_page": page,
        "version": version,
    }


def make_store() -> GraphStore:
    store = GraphStore()
    store.add_node("doc_ansm", "Document", source_name="ansm")
    for name, status in PILOT.items():
        store.add_node(f"drug:{name}", "Drug", name=name, pilot_status=status)
    return store


def run(rows: list[dict[str, str]]):
    store = make_store()
    report = add_ansm_edges(
        store, PILOT, rows, doc_id="doc_ansm", csv_name="ansm.csv", source_prefix="39a5e8c318a45bf1"
    )
    return store, report


def test_both_directions_make_one_edge_with_both_rows_in_provenance() -> None:
    store, report = run(
        [
            row("PARACETAMOL", "Warfarine", "contre-indication", "CI", "5"),
            row("Warfarine", "Paracétamol", "contre-indication", "CI", "9"),
        ]
    )
    assert report.pairs == 1 and report.edges == 1 and report.rows_outside_pilot == 0
    edge = store.edges("INTERACTS_WITH")[0]
    assert (edge["src"], edge["dst"]) == ("drug:paracétamol", "partner:WARFARINE")
    assert edge["provenance"] == {
        "doc_id": "doc_ansm",
        "row_ref": "ansm.csv data_rows=1,2 sha256_16=39a5e8c318a45bf1",
        "page": 5,
        "page_base": 0,
    }
    assert edge["attrs"]["level"] == "contre-indication"
    assert edge["attrs"]["dci_printed"] == "PARACETAMOL"
    assert store.get_node("partner:WARFARINE")["attrs"] == {
        "name": "Warfarine",
        "match_status": "unmatched",
    }


def test_composite_level_stays_empty_and_keeps_the_printed_codes() -> None:
    store, report = run(
        [row("ramipril", "X", "", "CI - ASDEC"), row("X", "ramipril", "", "CI - ASDEC")]
    )
    attrs = store.edges()[0]["attrs"]
    assert attrs["level"] == "" and attrs["level_raw"] == "CI - ASDEC"
    assert report.pairs_composite_level == 1 and report.pairs_missing_level == 0


def test_missing_level_is_kept_flagged_and_never_filled() -> None:
    store, report = run([row("ramipril", "Y", "", "", "19"), row("Y", "ramipril", "", "", "19")])
    attrs = store.edges()[0]["attrs"]
    assert attrs["level"] == "" and attrs["level_raw"] == ""
    assert report.pairs_missing_level == 1 and report.pairs_composite_level == 0


def test_rows_of_one_pair_that_disagree_give_a_conflict_and_no_level() -> None:
    store, report = run(
        [
            row("ramipril", "Z", "précaution d'emploi", "PE"),
            row("Z", "ramipril", "à prendre en compte", "APEC"),
        ]
    )
    attrs = store.edges()[0]["attrs"]
    assert attrs["level"] == "" and attrs["level_conflict"] is True
    assert attrs["level_raws_seen"] == ["APEC", "PE"]
    assert report.pairs_level_conflict == 1


def test_to_verify_drug_flags_its_edge_and_a_salt_name_is_an_ambiguous_partner() -> None:
    store, _ = run(
        [
            row("AMLODIPINE", "RAMIPRIL BESILATE", "contre-indication", "CI"),
            row("RAMIPRIL BESILATE", "AMLODIPINE", "contre-indication", "CI"),
        ]
    )
    edge = store.edges()[0]
    assert edge["src"] == "drug:amlodipine" and edge["attrs"]["pilot_status"] == "to_verify"
    assert store.get_node(edge["dst"])["attrs"]["match_status"] == "ambiguous"


def test_pairs_outside_the_pilot_are_counted_and_not_added() -> None:
    store, report = run(
        [row("A", "B", "contre-indication", "CI"), row("B", "A", "contre-indication", "CI")]
    )
    assert store.edges() == [] and report.rows_outside_pilot == 2 and report.pairs == 0


def test_pilot_drugs_without_a_pair_are_listed() -> None:
    _, report = run([row("paracétamol", "X", "contre-indication", "CI")])
    assert report.pilot_without_pair == ["ramipril", "amlodipine"]


def test_missing_document_node_adds_nothing() -> None:
    store = GraphStore()
    store.add_node("drug:paracétamol", "Drug", name="paracétamol")
    report = add_ansm_edges(
        store,
        PILOT,
        [row("paracétamol", "X", "contre-indication", "CI")],
        doc_id="doc_ansm",
        csv_name="ansm.csv",
        source_prefix="p",
    )
    assert store.edges() == [] and "not in the graph" in report.skipped_reason


def test_every_ansm_edge_has_provenance() -> None:
    store, _ = run(
        [
            row("paracétamol", "X", "contre-indication", "CI"),
            row("X", "paracétamol", "contre-indication", "CI"),
            row("ramipril", "Q", "", "ASDEC - PE"),
        ]
    )
    assert len(store.edges()) == 2
    assert all(e["provenance"]["doc_id"] and e["provenance"]["row_ref"] for e in store.edges())
