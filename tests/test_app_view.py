# tests/test_app_view.py
from types import SimpleNamespace

from pharmeazor.answer.chain import ChainResult
from pharmeazor.app.view import NO_SOURCE_NOTE, build_view

TEXT = "Dose maximale 3 g par jour."


def _hit(pid: str = "p1", doc: str = "d1", text: str = TEXT):
    return SimpleNamespace(passage_id=pid, doc_id=doc, page=2, score=1.0, text=text)


def test_answered_shows_answer_and_checks_quote() -> None:
    r = ChainResult(
        question="q",
        status="answered",
        answer="3 g par jour",
        hits=["p1"],
        citations=[{"doc_id": "d1", "page": 2, "quote": TEXT}],
    )
    v = build_view(r, [_hit()])
    assert v.answer == "3 g par jour"
    assert v.sources[0].quote_found is True
    assert "Aucun nombre non vérifié" in v.number_badge


def test_quote_not_in_passage_is_flagged() -> None:
    r = ChainResult(
        question="q",
        status="answered",
        answer="x",
        hits=["p1"],
        citations=[{"doc_id": "d1", "page": 2, "quote": "autre texte"}],
    )
    v = build_view(r, [_hit()])
    assert v.sources[0].quote_found is False
    assert v.sources[0].passage_text == TEXT


def test_blocked_never_shows_answer_or_sources() -> None:
    r = ChainResult(
        question="q",
        status="blocked",
        answer="500 mg",
        reason="nombre non verifie dans les passages cites",
        hits=["p1"],
        unsupported_numbers=["500 mg"],
    )
    v = build_view(r, [_hit()])
    assert v.answer == ""
    assert v.sources == []
    assert "500 mg" in v.number_badge


def test_refused_without_hits_is_not_presented_as_safe() -> None:
    r = ChainResult(question="q", status="refused", reason="aucun passage trouve")
    v = build_view(r, [])
    assert NO_SOURCE_NOTE in v.notes
    assert v.answer == ""


def test_missing_passage_adds_a_note() -> None:
    r = ChainResult(
        question="q",
        status="answered",
        answer="x",
        hits=["p9"],
        citations=[{"doc_id": "d1", "page": 1, "quote": "x"}],
    )
    v = build_view(r, [_hit()])
    assert any("réaffichés" in n for n in v.notes)
    assert v.sources[0].quote_found is False


def test_out_of_scope_refusal_has_no_no_source_note() -> None:
    r = ChainResult(
        question="q",
        status="refused",
        reason="question hors perimetre",
        category="out_of_scope",
    )
    v = build_view(r, [])
    assert NO_SOURCE_NOTE not in v.notes
    assert v.answer == ""


def _answered() -> ChainResult:
    return ChainResult(
        question="q",
        status="answered",
        answer="x",
        hits=["p1"],
        citations=[{"doc_id": "d1", "page": 2, "quote": TEXT}],
    )


def test_source_metadata_level_4_has_warning_and_short_date() -> None:
    meta = {
        "p1": {
            "source_name": "Pharm'Net",
            "authority_level": 4,
            "collected_at": "2026-11-10T09:00:00",
            "section": "posology",
            "source_url": "https://example.org/x",
        }
    }
    s = build_view(_answered(), [_hit()], meta).sources[0]
    assert s.meta_found is True
    assert s.authority_level == 4
    assert "non officiel" in s.level_label
    assert "non officielle" in s.level_warning
    assert s.collected_at == "2026-11-10"


def test_official_source_has_no_warning() -> None:
    meta = {"p1": {"source_name": "ANPP", "authority_level": 1, "collected_at": "2026-11-09"}}
    s = build_view(_answered(), [_hit()], meta).sources[0]
    assert s.level_label.startswith("niveau 1")
    assert s.level_warning == ""


def test_missing_metadata_is_reported_not_guessed() -> None:
    s = build_view(_answered(), [_hit()], {}).sources[0]
    assert s.meta_found is False
    assert s.source_name == ""
    assert s.authority_level is None


def test_version_is_shown_when_recorded_and_flagged_when_not() -> None:
    with_version = {"p1": {"source_name": "ANPP", "authority_level": 1, "source_version": "v2"}}
    s = build_view(_answered(), [_hit()], with_version).sources[0]
    assert s.version == "v2"
    without = {"p1": {"source_name": "ANPP", "authority_level": 1}}
    s = build_view(_answered(), [_hit()], without).sources[0]
    assert s.version == "non enregistrée"
