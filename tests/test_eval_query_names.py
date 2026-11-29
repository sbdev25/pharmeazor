"""Smoke test for scripts/eval_query_names.py on tiny invented data (no drug facts)."""

import csv
import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "eval_query_names.py"


def _load():
    spec = importlib.util.spec_from_file_location("eval_query_names", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _write_data(tmp_path):
    qs = [
        {
            "id": "q1",
            "question": "Quelle est la posologie d'arvelin ?",
            "category": "posology",
            "drugs": ["arvelin"],
            "annotation_status": "annotated",
            "reference_passage": ["p1"],
            "reference_source": "anpp",
        },
        {
            "id": "q2",
            "question": "Quel médicament dois-je prendre pour ma douleur ?",
            "category": "advice",
            "drugs": [],
            "annotation_status": "refusal",
            "reference_passage": [],
        },
    ]
    ps = [
        {
            "passage_id": "p1",
            "source_name": "anpp",
            "section": "posology",
            "drug_name": "arvelin",
            "text": "posologie adulte comprime",
        },
        {
            "passage_id": "p2",
            "source_name": "anpp",
            "section": "posology",
            "drug_name": "ozamycine",
            "text": "posologie adulte comprime",
        },
    ]
    (tmp_path / "q.jsonl").write_text("\n".join(json.dumps(q) for q in qs) + "\n", encoding="utf-8")
    (tmp_path / "p.jsonl").write_text("\n".join(json.dumps(p) for p in ps) + "\n", encoding="utf-8")
    with (tmp_path / "d.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_sheet_row", "brand_norm", "dci_norm"])
        w.writerows([["1", "KELMAR", "ARVELIN"], ["2", "RIFEX 150", "OZAMYCINE"]])
    with (tmp_path / "pilot.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "drug_no",
                "class",
                "dci_drug_list",
                "status_match",
                "source_sheet_rows",
                "role",
                "remark",
            ]
        )
        w.writerows(
            [
                ["1", "x", "arvelin", "yes", "1", "pilot", ""],
                ["2", "x", "zzz", "yes", "2", "reserve", ""],
            ]
        )


def test_report_runs_and_is_labelled(tmp_path):
    mod = _load()
    _write_data(tmp_path)
    report = mod.build_report(
        mod.load_questions(tmp_path / "q.jsonl"),
        mod.load_matcher(tmp_path / "d.csv"),
        mod.load_known(tmp_path / "pilot.csv"),
        tmp_path / "p.jsonl",
    )
    text = "\n".join(report)
    assert "DEVELOPMENT set" in text
    assert "Category agreement: 2 of 2 scored questions" in text
    assert "With an expected drug (n = 1): found 1" in text
    assert "Without an expected drug (n = 1): clean 1" in text
    assert "| no filter (baseline) | no |" in text
    assert "| oracle drug + category | yes |" in text
    assert "| realistic drug + category (query_names) | no | 1 of 1 |" in text


def test_load_known_keeps_only_pilot_rows(tmp_path):
    mod = _load()
    _write_data(tmp_path)
    assert mod.load_known(tmp_path / "pilot.csv") == ["arvelin"]


def test_load_matcher_rejects_missing_columns(tmp_path):
    mod = _load()
    (tmp_path / "bad.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        mod.load_matcher(tmp_path / "bad.csv")


def test_questions_file_is_never_modified(tmp_path):
    mod = _load()
    _write_data(tmp_path)
    before = (tmp_path / "q.jsonl").read_bytes()
    mod.build_report(
        mod.load_questions(tmp_path / "q.jsonl"),
        mod.load_matcher(tmp_path / "d.csv"),
        [],
        tmp_path / "p.jsonl",
    )
    assert (tmp_path / "q.jsonl").read_bytes() == before
