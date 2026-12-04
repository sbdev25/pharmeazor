import json

from pharmeazor.retrieve.harness import count_questions, load_annotated


def test_counts_annotated_and_total(tmp_path):
    annotated = {
        "id": "t1",
        "question": "question un",
        "annotation_status": "annotated",
        "reference_passage": "doc_x-00001",
    }
    other = {"id": "t2", "question": "question deux", "annotation_status": "unannotated"}
    path = tmp_path / "q.jsonl"
    path.write_text(json.dumps(annotated) + "\n\n" + json.dumps(other) + "\n", encoding="utf-8")

    assert count_questions(path) == 2
    assert len(load_annotated(path)) == 1
