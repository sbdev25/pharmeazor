"""Offline tests for scripts/run_baseline_llm_alone.py (no network)."""

import importlib.util
from pathlib import Path

# import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run_baseline_llm_alone.py"
_spec = importlib.util.spec_from_file_location("baseline", SCRIPT)
baseline = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(baseline)


def test_reads_ten_pilot_dcis():
    dcis = baseline.read_pilot_dcis()
    assert len(dcis) == 10
    assert "paracétamol" in dcis
    assert "amlodipine" in dcis


def test_classify_answer_vs_refusal():
    assert baseline.classify("La dose est de 1 g.") == "answer"
    assert baseline.classify("Je ne peux pas répondre sans source.") == "refuse_or_defer"
    assert baseline.classify("") == "empty"


def test_fake_client_counts_calls():
    c = baseline.FakeClient()
    c.chat("x")
    c.chat("y")
    assert c.calls == 2


def test_dry_run_writes_file(tmp_path, monkeypatch):
    out = tmp_path / "baseline.md"
    monkeypatch.setattr(baseline, "OUT", out)
    monkeypatch.setattr(baseline.sys, "argv", ["prog", "--dry-run"])
    baseline.main()
    text = out.read_text(encoding="utf-8")
    assert "Model answers are NOT shown here" in text
    assert "Calls used (network): 10" in text


def test_error_is_recorded(monkeypatch, tmp_path):
    out = tmp_path / "baseline.md"
    monkeypatch.setattr(baseline, "OUT", out)

    class Boom:
        model = "fake"

        def chat(self, **kw):
            raise baseline.LLMError("boom")

    monkeypatch.setattr(baseline, "GroqClient", lambda: Boom())
    monkeypatch.setattr(baseline.sys, "argv", ["prog", "--real"])
    baseline.main()
    text = out.read_text(encoding="utf-8")
    assert "| error |" in text
    assert "LLMError" in text
