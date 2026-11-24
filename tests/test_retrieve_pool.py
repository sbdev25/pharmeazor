"""Candidate pool size after the oracle filters."""

import json

from pharmeazor.retrieve.evaluate import evaluate, pool_size


def _passage(pid, drug, section):
    return {
        "passage_id": pid,
        "doc_id": pid.split("-")[0],
        "kind": "text",
        "section": section,
        "page": 1,
        "locator": "p1",
        "text": "paracetamol contraindications texte " + pid,
        "drug_name": drug,
        "source_name": "anpp",
        "authority_level": 1,
        "source_url": "u",
        "collected_at": "2026-11-15",
    }


PASSAGES = [
    _passage("doc_a-00001", "paracetamol", "contraindications"),
    _passage("doc_a-00002", "paracetamol", "posology"),
    _passage("doc_b-00001", "ibuprofene", "contraindications"),
]


def _write(tmp_path):
    ppath = tmp_path / "passages.jsonl"
    ppath.write_text("\n".join(json.dumps(p) for p in PASSAGES) + "\n", encoding="utf-8")
    q = {
        "id": "qx",
        "question": "paracetamol contraindications",
        "annotation_status": "annotated",
        "reference_passage": ["doc_a-00001"],
        "reference_source": "anpp",
        "drugs": ["paracetamol"],
        "category": "contraindications",
    }
    qpath = tmp_path / "q.jsonl"
    qpath.write_text(json.dumps(q) + "\n", encoding="utf-8")
    return str(qpath), str(ppath)


def test_pool_size_function():
    scope = [("anpp", "contraindications")]
    assert pool_size(PASSAGES, [], []) == 3
    assert pool_size(PASSAGES, ["paracetamol"], []) == 2
    assert pool_size(PASSAGES, [], scope) == 2
    assert pool_size(PASSAGES, ["paracetamol"], scope) == 1


def test_evaluate_rows_have_pool_and_nontrivial(tmp_path):
    qpath, ppath = _write(tmp_path)
    base = evaluate(qpath, ppath)[0]
    drug = evaluate(qpath, ppath, use_drug_filter=True)[0]
    both = evaluate(qpath, ppath, use_drug_filter=True, use_category_scope=True)[0]
    assert (base["pool"], drug["pool"], both["pool"]) == (3, 2, 1)
    assert both["hit"] is True
    assert both["nontrivial"] is False
    assert base["nontrivial"] is False
