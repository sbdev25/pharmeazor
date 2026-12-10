"""BRAND_OF stage: Brand nodes and BRAND_OF edges from the ministry nomenclature rows.

Nothing here is a drug fact. The rule is the one M1 confirmed:
- exact: the row's DCI equals a pilot drug name (after normalize) -> edge
- include: the DCI string is an allowlist line with status include -> edge
- hold: allowlist line with any other status -> no edge, pending
- anything else that mentions a pilot drug (salt not in the allowlist, possible
  combination) -> no edge, pending
- a brand that maps to more than one DCI over the whole nomenclature -> no edge

For the one-DCI check, exact, include, and hold rows count as their mapped
pilot drug. A hold row blocks exact/include rows for the same brand and drug:
all those rows remain pending and no edge is created. Exact + include without
a hold still creates one edge per (brand, drug). Its row_ref lists every
nomenclature row behind it. A second run on the same store adds no second edge.
The combination label is a text heuristic.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from pharmeazor.kg.store import GraphStore
from pharmeazor.normalize.text import normalize

NOMENCLATURE_REF = "configs/nomenclature.csv"
COMBINATION_HINT = re.compile(r"\+|/| ET ")


@dataclass
class BrandReport:
    brands: int = 0
    edges: int = 0
    edges_already_present: int = 0
    rows_exact: int = 0
    rows_include: int = 0
    pending_hold: list[str] = field(default_factory=list)
    pending_salt_or_combination: list[tuple[str, str]] = field(default_factory=list)
    pending_brand_several_dci: list[str] = field(default_factory=list)
    rows_without_brand: list[str] = field(default_factory=list)
    rows_without_ministry_doc: list[str] = field(default_factory=list)
    allowlist_unknown_drug: list[str] = field(default_factory=list)
    brands_without_edge: list[str] = field(default_factory=list)

    @property
    def pending_total(self) -> int:
        return sum(self.pending_by_reason().values())

    def pending_by_reason(self) -> dict[str, int]:
        labels = [label for _, label in self.pending_salt_or_combination]
        return {
            "salt_hold": len(self.pending_hold),
            "combination": labels.count("possible_combination"),
            "multiple_dci": len(self.pending_brand_several_dci),
            "outside_allowlist": labels.count("salt_or_other"),
        }

    def summary(self) -> str:
        counts = self.pending_by_reason()
        reasons = (
            f"salt hold={counts['salt_hold']}, "
            f"combination={counts['combination']}, "
            f"multiple DCI={counts['multiple_dci']}, "
            f"outside allowlist={counts['outside_allowlist']}"
        )
        brands = ", ".join(self.brands_without_edge) or "none"
        return (
            f"edges created: {self.edges}\n"
            f"pending rows: {self.pending_total} ({reasons})\n"
            f"brands without edge: {brands}"
        )


def _row_key(number: str) -> tuple[int, str]:
    return (int(number), number) if number.isdigit() else (10**9, number)


def _mentions(name: str, dci_n: str) -> bool:
    return re.search(rf"(?<![A-Z0-9]){re.escape(name)}(?![A-Z0-9])", dci_n) is not None


def _ministry_doc_id(store: GraphStore, drug_id: str) -> str | None:
    docs = [
        e["src"]
        for e in store.edges_of(drug_id, "DOCUMENTS")
        if e["dst"] == drug_id
        and store.get_node(e["src"])["attrs"].get("source_name") == "ministry"
    ]
    return sorted(docs)[0] if docs else None


def _edge_exists(store: GraphStore, brand_id: str, drug_id: str) -> bool:
    return any(e["dst"] == drug_id for e in store.edges_of(brand_id, "BRAND_OF"))


def add_brand_edges(
    store: GraphStore,
    pilot: dict[str, str],
    nomenclature_rows: list[dict[str, str]],
    allowlist_rows: list[dict[str, str]],
) -> BrandReport:
    """Add Brand nodes and BRAND_OF edges. Drug and ministry Document nodes must exist."""
    report = BrandReport()
    pilot_norm = {normalize(name): name for name in pilot}

    allow: dict[str, tuple[str, str]] = {}
    conflicted: set[str] = set()
    for line in allowlist_rows:
        drug = pilot_norm.get(normalize(line.get("drug")))
        if drug is None:
            report.allowlist_unknown_drug.append((line.get("dci_string") or "").strip())
            continue
        key_n = normalize(line.get("dci_string"))
        if not key_n:
            continue
        status = (line.get("status") or "").strip().lower()
        if key_n in conflicted:
            continue
        if key_n in allow:
            old_drug, old_status = allow[key_n]
            if old_drug != drug:
                conflicted.add(key_n)
                del allow[key_n]
                continue
            if old_status != status:
                status = "hold"
        allow[key_n] = (drug, status)

    # 1. classify every row of the whole nomenclature
    infos: list[dict[str, Any]] = []
    brand_keys: dict[str, set[str]] = defaultdict(set)
    printed: dict[str, str] = {}
    for row in nomenclature_rows:
        number = (row.get("row_number") or "").strip()
        dci_n = normalize(row.get("dci"))
        brand_raw = (row.get("brand") or "").strip()
        brand_n = normalize(brand_raw)
        drug: str | None = None
        kind = ""
        if dci_n in pilot_norm:
            drug, kind = pilot_norm[dci_n], "exact"
        elif dci_n in allow:
            drug, allow_status = allow[dci_n]
            kind = "include" if allow_status == "include" else "hold"
        key = f"drug:{drug}" if kind in ("exact", "include", "hold") else dci_n
        if brand_n:
            if dci_n:  # an empty DCI cell is not a second DCI
                brand_keys[brand_n].add(key)
            printed.setdefault(brand_n, brand_raw)
        infos.append(
            {"number": number, "dci_n": dci_n, "brand_n": brand_n, "drug": drug, "kind": kind}
        )

    # A hold blocks every exact/include row for the same Brand + pilot drug.
    hold_groups = {
        (info["brand_n"], info["drug"])
        for info in infos
        if info["brand_n"] and info["drug"] is not None and info["kind"] == "hold"
    }

    # 2. sort pilot rows into pending lists or (brand, drug) -> kind -> row numbers
    groups: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    candidates: set[str] = set()
    for info in infos:
        number, dci_n, brand_n = info["number"], info["dci_n"], info["brand_n"]
        drug, kind = info["drug"], info["kind"]
        if (
            drug is None
            and dci_n not in conflicted
            and not any(_mentions(n, dci_n) for n in pilot_norm)
        ):
            continue  # not a pilot row: out of scope, not counted
        if not brand_n:
            report.rows_without_brand.append(number)
            continue
        candidates.add(brand_n)
        if kind == "hold" or (
            drug is not None and (brand_n, drug) in hold_groups and kind in ("exact", "include")
        ):
            # Strict M1 rule: count the hold row and its exact/include counterpart(s)
            # as pending under the same salt-hold reason; never create an edge.
            report.pending_hold.append(number)
        elif kind == "":
            label = "possible_combination" if COMBINATION_HINT.search(dci_n) else "salt_or_other"
            report.pending_salt_or_combination.append((number, label))
        elif len(brand_keys[brand_n]) > 1:
            report.pending_brand_several_dci.append(number)
        else:
            groups[(brand_n, drug)][kind].append(number)

    # 3. write Brand nodes and BRAND_OF edges
    doc_cache: dict[str, str | None] = {}
    for (brand_n, drug), by_kind in sorted(groups.items()):
        numbers = [n for rows in by_kind.values() for n in rows]
        drug_id = f"drug:{drug}"
        brand_id = f"brand:{brand_n}"
        if store.has_node(brand_id) and _edge_exists(store, brand_id, drug_id):
            report.edges_already_present += 1
            continue
        if drug not in doc_cache:
            doc_cache[drug] = _ministry_doc_id(store, drug_id)
        doc_id = doc_cache[drug]
        if doc_id is None:
            report.rows_without_ministry_doc.extend(numbers)
            continue
        if not store.has_node(brand_id):
            store.add_node(brand_id, "Brand", name=printed[brand_n])
            report.brands += 1
        ordered = sorted(numbers, key=_row_key)
        attrs: dict[str, Any] = {"match_kind": "+".join(sorted(by_kind))}
        if pilot[drug] == "to_verify":
            attrs["pilot_status"] = "to_verify"
        provenance = {
            "doc_id": doc_id,
            "row_ref": f"{NOMENCLATURE_REF} row_number={','.join(ordered)}",
        }
        store.add_edge(brand_id, "BRAND_OF", drug_id, provenance, **attrs)
        report.edges += 1
        report.rows_exact += len(by_kind.get("exact", []))
        report.rows_include += len(by_kind.get("include", []))

    report.brands_without_edge = sorted(
        printed[b]
        for b in candidates
        if not (store.has_node(f"brand:{b}") and store.edges_of(f"brand:{b}", "BRAND_OF"))
    )
    return report
