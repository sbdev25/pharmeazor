import json

from pharmeazor.retrieve.bm25 import Bm25Index, in_scope
from pharmeazor.retrieve.evaluate import CATEGORY_SCOPE, evaluate


def _p(pid, source, section, text):
    return {
        "passage_id": pid,
        "source_name": source,
        "section": section,
        "drug_name": "x",
        "text": text,
    }


def _corpus():
    return [
        _p("a", "anpp", "posology", "adulte comprime"),
        _p("b", "anpp", "contraindications", "grossesse grossesse grossesse"),
        _p("c", "ministry", None, "hypertension arterielle"),
    ]


def test_in_scope_matches_source_and_optional_section():
    a, _, c = _corpus()
    assert in_scope(a, [("anpp", "posology")]) is True
    assert in_scope(a, [("anpp", "contraindications")]) is False
    assert in_scope(c, [("ministry", None)]) is True
    assert in_scope(a, [("ministry", None)]) is False
    assert in_scope(a, []) is True


def test_top_k_scope_restricts_candidates():
    index = Bm25Index(_corpus())
    assert index.top_k("adulte grossesse", k=1)[0][0]["passage_id"] == "b"
    scoped = index.top_k("adulte grossesse", k=1, scope=[("anpp", "posology")])
    assert scoped[0][0]["passage_id"] == "a"


def test_evaluate_category_scope_changes_hit_and_ignores_unknown_category(tmp_path):
    assert CATEGORY_SCOPE["posology"] == [("anpp", "posology")]
    questions = [
        {
            "id": "q1",
            "question": "adulte grossesse",
            "category": "posology",
            "annotation_status": "annotated",
            "reference_passage": ["a"],
            "reference_source": "anpp",
        },
        {
            "id": "q2",
            "question": "hypertension",
            "category": "other",
            "annotation_status": "annotated",
            "reference_passage": ["c"],
            "reference_source": "ministry",
        },
    ]
    p = tmp_path / "p.jsonl"
    q = tmp_path / "q.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in _corpus()) + "\n", encoding="utf-8")
    q.write_text("\n".join(json.dumps(x) for x in questions) + "\n", encoding="utf-8")
    base = evaluate(str(q), str(p), k=1)
    scoped = evaluate(str(q), str(p), k=1, use_category_scope=True)
    assert [r["hit"] for r in base] == [False, True]
    assert [r["hit"] for r in scoped] == [True, True]
    assert [r["scoped"] for r in scoped] == [True, False]
