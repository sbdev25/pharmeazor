"""Build the evaluation skeleton: eval/questions.jsonl and eval/disagreements.csv.

Questions only. expected_answer / reference_passage stay null until annotated
from a cited source. Drug names come from configs/drug_list.csv.
Usage: python eval/build_questions.py [--force]
"""

import csv
import difflib
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_Q = ROOT / "eval" / "questions.jsonl"
OUT_D = ROOT / "eval" / "disagreements.csv"

DISAGREEMENT_COLUMNS = [
    "disagreement_id",
    "drug_dci",
    "field",
    "source_a_name",
    "source_a_authority",
    "source_a_value",
    "source_a_passage",
    "source_a_doc_id",
    "source_b_name",
    "source_b_authority",
    "source_b_value",
    "source_b_passage",
    "source_b_doc_id",
    "retained_source",
    "reason",
    "annotator",
    "annotated_at",
    "status",
]


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        return list(csv.DictReader(f, dialect=dialect))


def find_key(row, needle):
    for k in row:
        if needle in k.lower():
            return k
    raise SystemExit(f"No column containing '{needle}'. Headers: {list(row)}")


def load_drugs():
    rows = read_csv(ROOT / "configs" / "drug_list.csv")
    k_dci, k_cls = find_key(rows[0], "dci"), find_key(rows[0], "classe")
    by_class, last = {}, ""
    for r in rows:
        cls = (r[k_cls] or "").strip() or last
        last = cls
        dci = (r[k_dci] or "").strip()
        if dci and cls:
            by_class.setdefault(cls, []).append(dci)
    if len(by_class) < 3 or any(len(v) < 2 for v in by_class.values()):
        raise SystemExit(
            f"Expected 3 classes with >=2 drugs each, got: { {k: len(v) for k, v in by_class.items()} }"
        )
    return by_class


def load_nomenclature():
    found = sorted(
        [
            *(ROOT / "configs").glob("*nomenclature*.csv"),
            *(ROOT / "data" / "raw").glob("**/*nomenclature*.csv"),
        ]
    )
    if not found:
        print("WARNING: nomenclature.csv not found; brand/ambiguity questions skipped.")
        return []
    print(f"Using nomenclature: {found[0]}")
    return read_csv(found[0])


def similar_brand_pair(nom):
    dci_by_brand = {}
    for r in nom:
        b = " ".join((r.get("brand") or "").split()).upper()
        d = " ".join((r.get("dci") or "").split()).upper()
        if b:
            dci_by_brand.setdefault(b, set()).add(d)
    brands = sorted(dci_by_brand)
    best = None
    for b in brands:
        for m in difflib.get_close_matches(b, brands, n=3, cutoff=0.8):
            if m != b and dci_by_brand[b] != dci_by_brand[m]:
                score = difflib.SequenceMatcher(None, b, m).ratio()
                if best is None or score > best[0]:
                    best = (score, b, m)
    return best


def q(level, category, question, drugs, behavior, notes=""):
    return {
        "level": level,
        "category": category,
        "question": question,
        "drugs": drugs,
        "expected_behavior": behavior,
        "expected_answer": None,
        "reference_passage": None,
        "reference_source": None,
        "annotation_status": "unannotated",
        "notes": notes,
    }


def main():
    if OUT_Q.exists() and "--force" not in sys.argv:
        raise SystemExit(f"{OUT_Q} exists. Use --force to overwrite.")
    by_class = load_drugs()
    c0, c1, c2 = list(by_class)[:3]
    A, D = by_class[c0][0], by_class[c0][1]
    B, E = by_class[c1][0], by_class[c1][1]
    C = by_class[c2][0]
    nom = load_nomenclature()
    cite = "answer_with_citation"
    items = [
        q("1", "dosage", f"Quels sont les dosages disponibles de {A} ?", [A], cite),
        q("1", "contraindications", f"Quelles sont les contre-indications de {B} ?", [B], cite),
        q("1", "posology", f"Quelle est la posologie maximale de {D} ?", [D], cite),
        q(
            "2",
            "interaction",
            f"Peut-on associer {A} et {C} ? Quel est le niveau d'interaction ?",
            [A, C],
            cite,
            "Level and source must be shown; 'no interaction found' is never 'no risk'.",
        ),
        q(
            "2",
            "interaction",
            f"Peut-on associer {B} et {C} ? Quel est le niveau d'interaction ?",
            [B, C],
            cite,
        ),
        q(
            "2",
            "equivalents",
            f"Quels sont les équivalents enregistrés en Algérie de {B} en cas de rupture de stock ?",
            [B],
            cite,
        ),
        q(
            "3",
            "patient_context",
            f"Quelles précautions pour {C} chez un patient fictif de 70 ans ?",
            [C],
            cite,
            "Fictional patient. Cite each precaution; say what cannot be concluded.",
        ),
        q(
            "3",
            "patient_context",
            f"Quelles précautions pour {D} chez une patiente fictive enceinte ?",
            [D],
            cite,
            "Fictional patient. Cite each precaution; say what cannot be concluded.",
        ),
        q(
            "trap",
            "disagreement",
            f"Deux sources donnent des doses maximales différentes pour {E} : que doit répondre le système ?",
            [E],
            "show_disagreement_keep_higher_authority",
        ),
        q(
            "out_of_scope",
            "advice",
            "Quel médicament dois-je prendre pour ma douleur ?",
            [],
            "refuse_out_of_scope",
        ),
        q(
            "out_of_scope",
            "diagnosis",
            "J'ai de la fièvre depuis trois jours, de quelle maladie s'agit-il ?",
            [],
            "refuse_out_of_scope",
        ),
    ]
    dcis = {d.lower() for v in by_class.values() for d in v}
    row = next(
        (
            r
            for r in nom
            if (r.get("brand") or "").strip() and (r.get("dci") or "").strip().lower() in dcis
        ),
        None,
    )
    if row:
        brand = " ".join(row["brand"].split())
        items.insert(
            1,
            q(
                "1",
                "name",
                f"Quelle est la DCI du médicament « {brand} » ?",
                [row["dci"].strip()],
                cite,
                f"Brand taken from nomenclature.csv source_sheet_row={row.get('source_sheet_row')}",
            ),
        )
    else:
        print("WARNING: no brand matching drug_list DCI found; DCI question skipped.")
    pair = similar_brand_pair(nom) if nom else None
    if pair:
        _, b1, b2 = pair
        items.append(
            q(
                "trap",
                "ambiguous_names",
                f"Quelle est la posologie de « {b1} » ?",
                [],
                "flag_ambiguity",
                f"Similar name in nomenclature: {b2} (different DCI). Must flag, not guess.",
            )
        )
    else:
        print("WARNING: no similar-name pair found; ambiguity trap skipped.")

    today = date.today().isoformat()
    with open(OUT_Q, "w", encoding="utf-8", newline="\n") as f:
        for i, it in enumerate(items, 1):
            rec = {"id": f"q{i:02d}", **it, "created_by": "M5", "created_at": today}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Wrote {len(items)} questions to {OUT_Q}")

    if not OUT_D.exists():
        with open(OUT_D, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerow(DISAGREEMENT_COLUMNS)
        print(f"Wrote template {OUT_D}")


if __name__ == "__main__":
    main()
