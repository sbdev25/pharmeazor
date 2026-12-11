"""List disagreement CANDIDATES between sources (a human confirms each one).

Compares, per drug and section family (posology, contraindications,
interactions), the quantities (value + unit) found in documents from
different sources. A pair is listed when both documents hold a value for the
same unit that the other one lacks. It cannot see product form (gel vs oral),
population or language: those are NOT disagreements, a human rules them out.
Nothing here is a drug fact; every line is copied from ingested text.

ANPP and DailyMed are grouped under "any" regardless of their section title, so
they always meet; other sources are grouped by family and only meet each other.
Fractions (dates like 10/2024, ratios like 150/100) are not quantities and are
ignored, so they cannot create noise candidates.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from itertools import combinations

from pharmeazor.verify.number_check import _extract, _normalize_text, _squash

FAMILIES = (
    ("poso", "posology"),
    ("dosage", "posology"),
    ("contre", "contraindications"),
    ("interact", "interactions"),
)
FIELDS = [
    "drug",
    "family",
    "unit",
    "a_doc",
    "a_source",
    "a_level",
    "a_only",
    "a_passage",
    "a_page",
    "a_line",
    "b_doc",
    "b_source",
    "b_level",
    "b_only",
    "b_passage",
    "b_page",
    "b_line",
]


def family(section: str) -> str | None:
    low = (section or "").lower()
    for key, name in FAMILIES:
        if key in low:
            return name
    return None


def quantities(text: str) -> set[tuple[str, str]]:
    try:
        items = _extract(_squash(_normalize_text(text)))
    except Exception:  # noqa: BLE001 - skip unparseable passages
        return set()
    found: set[tuple[str, str]] = set()
    for item in items:
        for q in (item.first, item.second):
            if (
                q is not None
                and q[1] is not None
                and q[1] != "frac"
                and not q[0].startswith("amb:")
            ):
                found.add((q[0], q[1]))
    return found


def find_line(text: str, value: str) -> str:
    pat = re.compile(r"(?<![\d.,])" + re.escape(value).replace(r"\.", "[.,]") + r"(?![\d])")
    for line in text.splitlines():
        if pat.search(line):
            return line.strip()
    return ""


def find_candidates(passages: list[dict], include_one_sided: bool = False) -> list[dict]:
    docs: dict = {}
    for p in passages:
        fam = family(p.get("section", ""))
        if fam is None and p["source_name"] == "dailymed":
            fam = "dailymed_unlabeled"
        if fam is None:
            continue
        key = (p["drug_name"], fam, p["doc_id"])
        d = docs.setdefault(
            key, {"source": p["source_name"], "level": p["authority_level"], "q": {}}
        )
        for q in quantities(p["text"]):
            d["q"].setdefault(q, (p["passage_id"], p.get("page"), find_line(p["text"], q[0])))

    by_group: dict = defaultdict(list)
    for (drug, fam, doc_id), d in docs.items():
        grp = "any" if d["source"] in ("anpp", "dailymed") else fam
        by_group[(drug, grp)].append((doc_id, d, fam))

    rows: list[dict] = []
    for (drug, _grp), entries in sorted(by_group.items()):
        for (ida, a, fa), (idb, b, fb) in combinations(
            sorted(entries, key=lambda e: (e[1]["level"], e[0])), 2
        ):
            if a["source"] == b["source"]:
                continue
            for unit in sorted({u for _, u in a["q"]} & {u for _, u in b["q"]}):
                va = {v for v, u in a["q"] if u == unit}
                vb = {v for v, u in b["q"] if u == unit}
                only_a, only_b = sorted(va - vb), sorted(vb - va)
                if not (only_a or only_b):
                    continue
                if not (only_a and only_b) and not include_one_sided:
                    continue
                ra = a["q"][(only_a[0], unit)] if only_a else ("", "", "")
                rb = b["q"][(only_b[0], unit)] if only_b else ("", "", "")
                rows.append(
                    {
                        "drug": drug,
                        "family": f"{fa} vs {fb}",
                        "unit": unit,
                        "a_doc": ida,
                        "a_source": a["source"],
                        "a_level": a["level"],
                        "a_only": " ".join(only_a),
                        "a_passage": ra[0],
                        "a_page": ra[1],
                        "a_line": ra[2],
                        "b_doc": idb,
                        "b_source": b["source"],
                        "b_level": b["level"],
                        "b_only": " ".join(only_b),
                        "b_passage": rb[0],
                        "b_page": rb[1],
                        "b_line": rb[2],
                    }
                )
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--passages", default="data/cache/passages.jsonl")
    ap.add_argument("--out", default=None)
    ap.add_argument("--all", action="store_true", help="include one-sided differences")
    args = ap.parse_args()
    with open(args.passages, encoding="utf-8") as fh:
        passages = [json.loads(line) for line in fh if line.strip()]
    rows = find_candidates(passages, include_one_sided=args.all)
    out = open(args.out, "w", encoding="utf-8", newline="") if args.out else sys.stdout
    writer = csv.DictWriter(out, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(rows)
    if args.out:
        out.close()
    print(f"{len(rows)} candidates (NOT confirmed disagreements)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
