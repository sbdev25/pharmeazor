"""Build q22-q33 from reference passages (answers copied, never typed).

Run from the repository root:
    python scripts/draft_questions.py                 # dry run, prints a summary
    python scripts/draft_questions.py q22 q23 q32     # dry run + full answers
    python scripts/draft_questions.py --write         # appends to eval/questions.jsonl

Every expected_answer is a slice of a passage of data/cache/passages.jsonl,
cut between two markers that must exist in the passage. Refuses to write if an
id already exists: the 21 existing lines are never touched.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PASSAGES = Path("data/cache/passages.jsonl")
QUESTIONS = Path("eval/questions.jsonl")
CREATED = "2026-11-27"

# (id, level, category, question, drugs, reference passages or None, source, notes)
SPECS = [
    (
        "q22",
        "1",
        "contraindications",
        "Quelles sont les contre-indications de PARACETAMOL BIOCARE ?",
        ["paracétamol"],
        ["doc_4a45643757d4-00003", "doc_4a45643757d4-00005"],
        "pharmnet",
        "section 4.3 is split over two passages; only the 4.3 text is kept (answer_spans)",
    ),
    (
        "q23",
        "1",
        "posology",
        "Quelle est la posologie usuelle de l'amoxicilline en granules pour suspension "
        "buvable 1 g chez l'adulte à fonction rénale normale ?",
        ["amoxicilline"],
        ["doc_c99fc43b6d63-00020"],
        "pharmnet",
        "usual dose sentence only; the passage also lists particular cases; level 4 source",
    ),
    (
        "q24",
        "1",
        "contraindications",
        "Quelles sont les contre-indications du paracetamole ?",
        ["paracétamol"],
        ["doc_827bd3b06282-00002", "doc_aae65393b8df-00002"],
        "anpp",
        "misspelled drug name on purpose; two ANPP documents with different lists",
    ),
    (
        "q25",
        "1",
        "posology",
        "Quelle est la posologie d'un gel d'ibuprofen ?",
        ["ibuprofène"],
        ["doc_4b9b361db5a6-00003"],
        "anpp",
        "misspelling on purpose; the only ANPP posology passage is a topical gel (voie locale)",
    ),
    (
        "q26",
        "1",
        "posology",
        "Quelle est la dose maximale par jour de paracétamol chez l'adulte ?",
        ["paracétamol"],
        ["doc_aae65393b8df-00003"],
        "anpp",
        "number question; one RCP (1000 mg tablets); other documents give other doses",
    ),
    (
        "q27",
        "1",
        "contraindications",
        "What are the contraindications of amlodipine?",
        ["amlodipine"],
        ["doc_2efb77d94d7a-00002", "doc_fc7966047fca-00002"],
        "anpp",
        "English question on French passages (cross-language test); two identical ANPP texts",
    ),
    (
        "q28",
        "1",
        "contraindications",
        "Dans quels cas ne faut-il pas utiliser le bisoprolol ?",
        ["bisoprolol"],
        ["doc_d24a031e9845-00002"],
        "anpp",
        "rephrased question; the list is introduced as applying to chronic heart failure",
    ),
    (
        "q29",
        "1",
        "indications",
        "Pour quelles maladies le métronidazole est-il indiqué ?",
        ["métronidazole"],
        ["doc_53b8d726b64e-00001", "doc_662b313ac9f2-00001"],
        "anpp",
        "two ANPP documents with the same list (bullet characters differ)",
    ),
    (
        "q30",
        "2",
        "interactions",
        "Quel est le niveau d'interaction entre l'acide acétylsalicylique et " "l'acétazolamide ?",
        ["acide acétylsalicylique"],
        ["doc_de429fd7decd-00009"],
        "ansm",
        "one ANSM row, not all interactions of the drug; stored in both directions",
    ),
    (
        "q31",
        "2",
        "interactions",
        "Quel est le niveau d'interaction entre la clarithromycine et l'atazanavir ?",
        ["clarithromycine"],
        ["doc_de429fd7decd-00382"],
        "ansm",
        "one ANSM row, not all interactions of the drug; stored in both directions",
    ),
    (
        "q32",
        "1",
        "indications",
        "À quoi sert le valsartan ?",
        ["valsartan"],
        ["doc_4843bbee2c40-00001", "doc_4843bbee2c40-00002"],
        "dailymed",
        "English US label, French question (cross-language); highlights, not a full section",
    ),
    (
        "q33",
        "1",
        "dosage",
        "Quelles formes et quels dosages existent pour le ramipril ?",
        ["ramipril"],
        None,
        "ministry",
        "ministry ramipril rows; form and dosage copied per row, deduplicated, "
        "spellings not merged (e.g. '10 MG' vs '10MG')",
    ),
]

# (passage_id, start marker, end marker or None = to the end of the passage).
# Markers are phrases that exist in the passage; nothing is typed as an answer.
SPANS: dict[str, list[tuple[str, str, str | None]]] = {
    "q22": [
        ("doc_4a45643757d4-00003", "4.3- Contre-indication", "Insuffisance hépatocellulaire."),
        ("doc_4a45643757d4-00005", "En raison de la présence d’aspartam", "phénylcétonurie."),
    ],
    "q23": [
        ("doc_c99fc43b6d63-00020", "La posologie usuelle est de 1-1,5", "2 à 3 prises."),
    ],
    "q32": [
        ("doc_4843bbee2c40-00001", "Valsartan tablets are an angiotensin II", None),
        ("doc_4843bbee2c40-00002", "left ventricular failure", "(1.3)"),
    ],
}


def cut(text: str, start: str, end: str | None) -> str:
    """Exact slice of text from the start marker to the end marker (both included)."""
    i = text.find(start)
    if i < 0:
        raise SystemExit(f"start marker not found: {start!r}")
    if end is None:
        return text[i:].strip()
    j = text.find(end, i)
    if j < 0:
        raise SystemExit(f"end marker not found: {end!r}")
    return text[i : j + len(end)].strip()


def ministry_fields(text: str) -> str:
    """'form' and 'dosage' values of one ministry row, copied between known keys."""
    flat = " ".join(text.split())
    if " form: " not in flat or " dosage: " not in flat or " packaging: " not in flat:
        raise SystemExit(f"unexpected ministry row layout: {flat[:80]!r}")
    form = flat.split(" form: ", 1)[1].split(" dosage: ", 1)[0]
    dosage = flat.split(" dosage: ", 1)[1].split(" packaging: ", 1)[0]
    return f"{form} {dosage}"


def load() -> dict[str, dict]:
    with PASSAGES.open(encoding="utf-8") as f:
        return {p["passage_id"]: p for p in map(json.loads, f)}


def build(by_id: dict[str, dict]) -> list[dict]:
    rows = []
    for qid, level, cat, question, drugs, refs, source, notes in SPECS:
        if refs is None:  # all ministry rows of the drug, taken from the file
            refs = sorted(
                pid
                for pid, p in by_id.items()
                if p["source_name"] == "ministry" and p["drug_name"] == drugs[0]
            )
            parts = [ministry_fields(by_id[pid]["text"]) for pid in refs]
            expected = "\n".join(sorted(set(parts)))
        else:
            missing = [r for r in refs if r not in by_id]
            if missing:
                raise SystemExit(f"{qid}: unknown passage ids {missing}")
            if qid in SPANS:
                span_ids = {pid for pid, _, _ in SPANS[qid]}
                if not span_ids <= set(refs):
                    raise SystemExit(f"{qid}: span passage not in reference_passage")
                parts = [cut(by_id[pid]["text"], s, e) for pid, s, e in SPANS[qid]]
                for (pid, _, _), part in zip(SPANS[qid], parts, strict=True):
                    assert part in by_id[pid]["text"], f"{qid}: slice is not verbatim"
            else:
                parts = [by_id[r]["text"].strip() for r in refs]
            expected = "\n\n".join(parts)
        rows.append(
            {
                "id": qid,
                "level": level,
                "category": cat,
                "question": question,
                "drugs": drugs,
                "expected_behavior": "answer_with_citation",
                "expected_answer": expected,
                "reference_passage": refs,
                "reference_source": source,
                "annotation_status": "annotated",
                "notes": notes,
                "created_by": "M3",
                "created_at": CREATED,
            }
        )
    return rows


def main() -> None:
    show = {a for a in sys.argv[1:] if not a.startswith("--")}
    by_id = load()
    rows = build(by_id)
    for r in rows:
        n = len(r["reference_passage"])
        print(r["id"], r["reference_source"], f"{n} passages,", len(r["expected_answer"]), "chars")
        print("   ", " ".join(r["expected_answer"].split())[:140])
    for r in rows:
        if r["id"] in show:
            print("-----", r["id"])
            print(r["expected_answer"])
    if "--write" not in sys.argv:
        return
    with QUESTIONS.open(encoding="utf-8") as f:
        existing = {json.loads(line)["id"] for line in f}
    clash = existing & {r["id"] for r in rows}
    if clash:
        raise SystemExit(f"ids already present: {sorted(clash)}")
    with QUESTIONS.open("a", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("appended", len(rows))


if __name__ == "__main__":
    main()
