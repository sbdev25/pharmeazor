# scripts/rank_missed.py
"""Rank of the reference passage for missed held-out questions (read-only diagnosis).

Prints two markdown tables: ranks (BM25, embeddings, hybrid; no filter / detected) and
evidence for the cause of each miss (metadata only, no passage text). Nothing under src/
is changed or tuned. Set type: held-out v3, written by M3 / Claude, not independent.

Rank = position in the list the retriever returns for a very large k. ">N" means the
reference is not among the N passages returned (the list may be shorter than the pool).

Usage (repo root):
  PYTHONPATH=src:. python3 scripts/rank_missed.py \
      --questions eval/heldout_questions_v2_annotated.jsonl \
      --query-tag multilingual-e5-small_heldout_v3_2026-12-05 q45 q46 q47 q53 q57 q58
"""

from __future__ import annotations

import argparse
import json
import unicodedata
from pathlib import Path

BIG_K = 5000  # larger than the 4,536-passage pool: asks for the full ranking
# Surface forms written in the question when they differ from the DCI (typo, brand).
SURFACE = {"q45": ["amoxiciline"], "q46": ["amlor"], "q47": ["ibuprofene"]}


def rank_of(passage_ids: list[str], refs: set[str]) -> int | None:
    """1-based rank of the first reference passage in a ranked list, None if absent."""
    for i, pid in enumerate(passage_ids, start=1):
        if pid in refs:
            return i
    return None


def fmt_rank(rank: int | None, n_returned: int) -> str:
    return str(rank) if rank is not None else f">{n_returned}"


def norm(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in decomposed if unicodedata.category(c) != "Mn")


def _read_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _label(rec: dict | None) -> str:
    return f"{rec['source_name']}:{rec['drug_name']}" if rec else "inconnu"


def _run_one(retriever, question: str, refs: set[str], **kw) -> tuple[str, str | None]:
    try:
        hits = retriever.search(question, BIG_K, **kw)
    except Exception as exc:  # reported as is, never hidden
        return f"erreur {type(exc).__name__}", None
    ids = [h.passage_id for h in hits]
    return fmt_rank(rank_of(ids, refs), len(ids)), (ids[0] if ids else None)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--questions", required=True)
    ap.add_argument("--query-tag", required=True)
    ap.add_argument("--passages", default="data/cache/passages.jsonl")
    ap.add_argument("--cache", default="data/cache")
    ap.add_argument("--dictionary", default="configs/drug_dictionary.csv")
    ap.add_argument("--pilot", default="configs/pilot_set.csv")
    args = ap.parse_args(argv)

    from pharmeazor.retrieve.detected import Detector, load_known, load_matcher
    from scripts.compare_harness import build_retrievers

    questions = {q["id"]: q for q in _read_jsonl(args.questions)}
    passages = {p["passage_id"]: p for p in _read_jsonl(args.passages)}
    detector = Detector(load_matcher(args.dictionary), load_known(args.pilot))
    retrievers = build_retrievers(args.passages, args.questions, Path(args.cache), args.query_tag)

    head = "| Question | Texte | Passage attendu | " + " | ".join(
        f"{r.name} (sans filtre / détecté)" for r in retrievers
    )
    print(head + " |")
    print("|" + "---|" * (3 + len(retrievers)))
    evidence: list[str] = []
    for qid in args.ids:
        q = questions[qid]
        refs = set(q.get("reference_passage") or [])
        drug, cat = detector(q["question"])
        cells, tops = [], []
        for r in retrievers:
            nf, _ = _run_one(r, q["question"], refs)
            det, top = _run_one(r, q["question"], refs, drug=drug, category=cat)
            cells.append(f"{nf} / {det}")
            tops.append(_label(passages.get(top)) if top else "aucun")
        print(
            f"| {qid} | {q['question']} | {', '.join(sorted(refs)) or 'aucun'} | "
            + " | ".join(cells)
            + " |"
        )
        recs = [passages[p] for p in refs if p in passages]
        text = norm(" ".join(p["text"] for p in recs))
        canon = ", ".join(
            f"{d}:{'oui' if norm(d) in text else 'non'}" for d in q.get("drugs") or []
        )
        surf = ", ".join(f"{s}:{'oui' if s in text else 'non'}" for s in SURFACE.get(qid, []))
        meta = "; ".join(
            f"{p['source_name']} niveau {p['authority_level']} {p['drug_name']} / {p['section']}"
            for p in recs
        )
        other = "oui" if "autre produit" in (q.get("notes") or "").lower() else "non"
        evidence.append(
            f"| {qid} | ({drug}, {cat}) | {meta or 'inconnu'} | {canon or '-'} | {surf or '-'} "
            f"| {other} | "
            + " ; ".join(f"{r.name}: {t}" for r, t in zip(retrievers, tops, strict=True))
            + " |"
        )
    print()
    print(
        "| Question | Détecté (médicament, catégorie) | Passage attendu (métadonnées) "
        "| DCI dans le passage | Forme écrite dans la question dans le passage "
        "| Note annotateur: autre produit | Premier résultat (détecté) |"
    )
    print("|---|---|---|---|---|---|---|")
    print("\n".join(evidence))


if __name__ == "__main__":
    main()
