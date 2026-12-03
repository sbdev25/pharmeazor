import csv
import hashlib
from pathlib import Path

import pytest

from pharmeazor.kg.build import build_graph, load_pilot
from pharmeazor.kg.store import GraphStore

HASH_A = "a" * 64
HASH_V = "c" * 64
ANSM_BYTES = b"drug_a,drug_b\nX,Y\n"

LOOKUP_FIELDS = [
    "doc_id",
    "drug_name",
    "source_name",
    "source_url",
    "collected_at",
    "language",
    "authority_level",
    "format",
    "content_hash",
    "raw_file",
    "text_file",
    "raw_sha256_prefix16",
]
MANIFEST_FIELDS = [
    "file_path",
    "drug",
    "source",
    "source_url",
    "collected_at",
    "language",
    "authority_level",
    "format",
    "source_version",
    "doc_type",
    "notes",
]


def write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def lookup_row(doc_id: str, drug: str, source: str, prefix: str, url: str = "u") -> dict[str, str]:
    return {
        "doc_id": doc_id,
        "drug_name": drug,
        "source_name": source,
        "source_url": url,
        "collected_at": "2026-11-15T00:00:00",
        "language": "fr",
        "authority_level": "1",
        "format": "pdf-text",
        "content_hash": "h",
        "raw_file": "r",
        "text_file": "t",
        "raw_sha256_prefix16": prefix,
    }


def manifest_row(drug: str, url: str = "u", notes: str = "", version: str = "") -> dict[str, str]:
    return {
        "file_path": "f",
        "drug": drug,
        "source": "s",
        "source_url": url,
        "collected_at": "c",
        "language": "fr",
        "authority_level": "1",
        "format": "pdf-text",
        "source_version": version,
        "doc_type": "d",
        "notes": notes,
    }


def write_pilot(path: Path) -> None:
    fields = [
        "drug_no",
        "class",
        "dci_drug_list",
        "status_match",
        "source_sheet_rows",
        "role",
        "remark",
    ]
    base = {"class": "c", "source_sheet_rows": "1", "remark": ""}
    rows = [
        {
            **base,
            "drug_no": "1",
            "dci_drug_list": "paracétamol",
            "status_match": "yes",
            "role": "pilot",
        },
        {
            **base,
            "drug_no": "2",
            "dci_drug_list": "amlodipine",
            "status_match": "to verify",
            "role": "pilot",
        },
        {
            **base,
            "drug_no": "3",
            "dci_drug_list": "kétoprofène",
            "status_match": "yes",
            "role": "reserve",
        },
    ]
    write_csv(path, fields, rows)


def setup(tmp_path: Path) -> tuple[Path, Path, Path, list[dict[str, str]]]:
    manifests = tmp_path / "manual"
    manifests.mkdir()
    write_csv(
        manifests / "manifest_anpp.csv",
        MANIFEST_FIELDS,
        [manifest_row("paracétamol", notes=f"x sha256 {HASH_A}")],
    )
    write_csv(
        manifests / "manifest_dailymed.csv",
        MANIFEST_FIELDS,
        [manifest_row("paracétamol", notes=f"HOLD sha256 {HASH_V}")],
    )
    write_csv(
        manifests / "manifest_dailymed_verified.csv",
        MANIFEST_FIELDS,
        [manifest_row("paracétamol", notes=f"sha256 {HASH_V}")],
    )
    write_csv(
        manifests / "manifest_nomenclature.csv",
        MANIFEST_FIELDS,
        [manifest_row("amlodipine", url="miph", version="Aug 2026")],
    )
    ansm_csv = tmp_path / "ansm.csv"
    ansm_csv.write_bytes(ANSM_BYTES)
    ansm_prefix = hashlib.sha256(ANSM_BYTES).hexdigest()[:16]
    write_csv(
        manifests / "manifest_ansm.csv",
        MANIFEST_FIELDS,
        [manifest_row("interactions", url="ansm-url", version="15 Sept 2023")],
    )
    pilot = tmp_path / "pilot_set.csv"
    write_pilot(pilot)
    lookup = [
        lookup_row("doc_anpp", "paracétamol", "anpp", HASH_A[:16]),
        lookup_row("doc_dm", "paracétamol", "dailymed", HASH_V[:16]),
        lookup_row("doc_min", "amlodipine", "ministry", "zz", url="miph"),
        lookup_row("doc_ansm", "interactions (all drugs)", "ansm", ansm_prefix, url="ansm-url"),
    ]
    return manifests, ansm_csv, pilot, lookup


def test_load_pilot_keeps_pilot_rows_only_and_maps_status(tmp_path: Path) -> None:
    pilot = tmp_path / "pilot_set.csv"
    write_pilot(pilot)
    assert load_pilot(pilot) == {"paracétamol": "confirmed", "amlodipine": "to_verify"}


def test_load_pilot_rejects_an_unknown_status(tmp_path: Path) -> None:
    path = tmp_path / "pilot_set.csv"
    fields = ["dci_drug_list", "status_match", "role"]
    write_csv(path, fields, [{"dci_drug_list": "x", "status_match": "maybe", "role": "pilot"}])
    with pytest.raises(ValueError):
        load_pilot(path)


def test_documents_are_linked_and_edges_carry_manifest_row_provenance(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    store = GraphStore()
    report = build_graph(store, load_pilot(pilot), lookup, manifests, ansm_csv)
    assert report.skipped == []
    assert report.drugs == 2 and report.documents == 4 and report.documents_edges == 3
    assert report.documents_without_drug_edge == ["doc_ansm"]
    edges = {e["src"]: e for e in store.edges("DOCUMENTS")}
    assert edges["doc_anpp"]["provenance"] == {
        "doc_id": "doc_anpp",
        "row_ref": "manifest_anpp.csv data_row=1",
    }
    assert edges["doc_dm"]["provenance"]["row_ref"] == "manifest_dailymed_verified.csv data_row=1"
    assert edges["doc_min"]["attrs"] == {"pilot_status": "to_verify"}
    assert store.get_node("doc_min")["attrs"]["source_version"] == "Aug 2026"
    assert store.get_node("doc_ansm")["attrs"]["source_version"] == "15 Sept 2023"
    assert store.get_node("doc_anpp")["attrs"]["authority_level"] == 1


def test_reserve_drugs_get_no_node(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    store = GraphStore()
    build_graph(store, load_pilot(pilot), lookup, manifests, ansm_csv)
    assert not store.has_node("drug:kétoprofène")


def test_dailymed_hash_only_in_the_full_hold_list_is_skipped(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    write_csv(manifests / "manifest_dailymed_verified.csv", MANIFEST_FIELDS, [])
    store = GraphStore()
    report = build_graph(store, load_pilot(pilot), lookup, manifests, ansm_csv)
    assert ("doc_dm", "0 manifest rows matched, expected 1") in report.skipped
    assert not store.has_node("doc_dm")


def test_ambiguous_manifest_match_is_skipped(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    write_csv(
        manifests / "manifest_anpp.csv",
        MANIFEST_FIELDS,
        [
            manifest_row("paracétamol", notes=f"sha256 {HASH_A}"),
            manifest_row("paracétamol", notes=f"sha256 {HASH_A}"),
        ],
    )
    store = GraphStore()
    report = build_graph(store, load_pilot(pilot), lookup, manifests, ansm_csv)
    assert ("doc_anpp", "2 manifest rows matched, expected 1") in report.skipped


def test_ansm_csv_with_the_wrong_hash_is_refused(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    ansm_csv.write_bytes(b"other content")
    store = GraphStore()
    report = build_graph(store, load_pilot(pilot), lookup, manifests, ansm_csv)
    assert ("doc_ansm", "ANSM CSV hash does not match the lookup") in report.skipped


def test_explicitly_skipped_document_has_no_node(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    store = GraphStore()
    report = build_graph(
        store, load_pilot(pilot), lookup, manifests, ansm_csv, skip_doc_ids=frozenset({"doc_dm"})
    )
    assert ("doc_dm", "excluded by --skip-doc-id") in report.skipped
    assert not store.has_node("doc_dm")


def test_every_edge_has_provenance(tmp_path: Path) -> None:
    manifests, ansm_csv, pilot, lookup = setup(tmp_path)
    store = GraphStore()
    build_graph(store, load_pilot(pilot), lookup, manifests, ansm_csv)
    assert store.edges() and all(e["provenance"].get("doc_id") for e in store.edges())


def test_dailymed_row_with_holdings_in_the_notes_is_kept_and_linked(tmp_path: Path) -> None:
    # Regression guard: "Holdings" is part of a company name, not a HOLD status.
    # HOLD is decided only by which manifest file is read, never by note text.
    url = (
        "https://dailymed.nlm.nih.gov/dailymed/getFile.cfm"
        "?setid=055bb582-67cd-425a-8823-d543c14305ce&type=pdf"
    )
    notes = (
        "Ramipril capsules; Rising Pharma Holdings; sha256 "
        "7fd45289fa920defcb9b695d4d03a901d81d3e7d72bee44699c6f7a8d7e3bc3f; "
        "printed company: Rising Pharma Holdings; the file name does not match "
        "the printed company (file name is wrong); M1 opened the same URL and "
        "found the same company; also Revised: 09/2026; no Patient Information section"
    )
    manifests = tmp_path / "manual"
    manifests.mkdir()
    manifest_path = manifests / "manifest_dailymed_verified.csv"
    write_csv(manifest_path, MANIFEST_FIELDS, [manifest_row("ramipril", url=url, notes=notes)])
    lookup = [lookup_row("doc_32a3b1715277", "ramipril", "dailymed", "7fd45289fa920def", url=url)]

    store = GraphStore()
    report = build_graph(store, {"ramipril": "confirmed"}, lookup, manifests)

    assert report.skipped == []
    assert report.documents == 1 and report.documents_edges == 1
    assert store.get_node("doc_32a3b1715277")["attrs"]["source_url"] == url
    edge = store.edges("DOCUMENTS")[0]
    assert (edge["src"], edge["dst"]) == ("doc_32a3b1715277", "drug:ramipril")
    assert edge["provenance"] == {
        "doc_id": "doc_32a3b1715277",
        "row_ref": "manifest_dailymed_verified.csv data_row=1",
    }
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        assert [row["notes"] for row in csv.DictReader(handle)] == [notes]


def test_load_pilot_rejects_a_file_without_the_role_column(tmp_path: Path) -> None:
    path = tmp_path / "pilot_set.csv"
    fields = ["dci_drug_list", "status_match"]
    write_csv(path, fields, [{"dci_drug_list": "x", "status_match": "yes"}])
    with pytest.raises(ValueError, match="lacks columns"):
        load_pilot(path)


def test_load_pilot_rejects_a_file_with_no_pilot_rows(tmp_path: Path) -> None:
    path = tmp_path / "pilot_set.csv"
    fields = ["dci_drug_list", "status_match", "role"]
    write_csv(path, fields, [{"dci_drug_list": "x", "status_match": "yes", "role": "reserve"}])
    with pytest.raises(ValueError, match="no row with role"):
        load_pilot(path)
