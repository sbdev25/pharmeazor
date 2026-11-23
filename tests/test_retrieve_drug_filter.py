import json

from pharmeazor.retrieve.bm25 import Bm25Index, matches_drug
from pharmeazor.retrieve.evaluate import evaluate

PARA = "parac\u00e9tamol"


def _anpp(pid, drug, text):
    return {"passage_id": pid, "source_name": "anpp", "drug_name": drug, "text": text}


def _ansm(text):
    return {
        "passage_id": "x",
        "source_name": "ansm",
        "drug_name": "interactions (all drugs)",
        "text": text,
    }


def test_matches_drug_folds_accents_and_case_and_empty_means_no_filter():
    p = _anpp("a", PARA, "t")
    assert matches_drug(p, ["PARACETAMOL"]) is True
    assert matches_drug(p, ["amlodipine"]) is False
    assert matches_drug(p, []) is True


def test_matches_drug_ansm_reads_only_drug_a_and_drug_b_lines():
    in_name = "drug_a: PARACETAMOL\ndrug_a_note: (n)\ndrug_b: ALCOOL\ndescription: d"
    only_elsewhere = (
        "drug_a: CLASSE X\ndrug_a_note: (paracetamol)\ndrug_b: ALCOOL\ndescription: paracetamol"
    )
    assert matches_drug(_ansm(in_name), [PARA]) is True
    assert matches_drug(_ansm(only_elsewhere), [PARA]) is False


def _corpus():
    return [
        _anpp("a", "ibuprof\u00e8ne", "posologie adulte gel"),
        _anpp("b", PARA, "enfant suspension buvable"),
        _anpp("c", "amlodipine", "hypertension arterielle"),
    ]


def test_top_k_drug_filter_restricts_candidates():
    index = Bm25Index(_corpus())
    assert index.top_k("posologie", k=1)[0][0]["passage_id"] == "a"
    assert index.top_k("posologie", k=1, drugs=[PARA])[0][0]["passage_id"] == "b"
    assert index.top_k("posologie", k=1, drugs=None)[0][0]["passage_id"] == "a"


def test_evaluate_drug_filter_changes_hit_and_skips_questions_without_drugs(tmp_path):
    questions = [
        {
            "id": "q1",
            "question": "posologie",
            "annotation_status": "annotated",
            "reference_passage": ["b"],
            "reference_source": "anpp",
            "drugs": [PARA],
        },
        {
            "id": "q2",
            "question": "hypertension",
            "annotation_status": "annotated",
            "reference_passage": ["c"],
            "reference_source": "anpp",
        },
    ]
    p = tmp_path / "p.jsonl"
    q = tmp_path / "q.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in _corpus()) + "\n", encoding="utf-8")
    q.write_text("\n".join(json.dumps(x) for x in questions) + "\n", encoding="utf-8")
    base = evaluate(str(q), str(p), k=1)
    filt = evaluate(str(q), str(p), k=1, use_drug_filter=True)
    assert [r["hit"] for r in base] == [False, True]
    assert [r["hit"] for r in filt] == [True, True]
    assert [r["filtered"] for r in filt] == [True, False]
