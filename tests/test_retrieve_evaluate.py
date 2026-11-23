import json

from pharmeazor.retrieve.evaluate import evaluate, summarize


def test_evaluate_scores_only_annotated_and_reports_hits(tmp_path):
    passages = [
        {"passage_id": "a", "text": "paracetamol comprime 500 mg"},
        {"passage_id": "b", "text": "amlodipine hypertension arterielle"},
        {"passage_id": "c", "text": "ibuprofene gel voie locale"},
    ]
    questions = [
        {
            "id": "q1",
            "question": "paracetamol 500 mg",
            "annotation_status": "annotated",
            "reference_passage": ["a"],
            "reference_source": "anpp",
        },
        {
            "id": "q2",
            "question": "amlodipine",
            "annotation_status": "annotated",
            "reference_passage": ["c"],
            "reference_source": "anpp",
        },
        {
            "id": "q3",
            "question": "anything",
            "annotation_status": "unannotated",
            "reference_passage": None,
            "reference_source": None,
        },
    ]
    p = tmp_path / "p.jsonl"
    q = tmp_path / "q.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in passages) + "\n", encoding="utf-8")
    q.write_text("\n".join(json.dumps(x) for x in questions) + "\n", encoding="utf-8")
    rows = evaluate(str(q), str(p), k=1)
    assert [r["id"] for r in rows] == ["q1", "q2"]
    assert rows[0]["hit"] is True
    assert rows[1]["hit"] is False
    assert summarize(rows)["ALL"] == (1, 2)
