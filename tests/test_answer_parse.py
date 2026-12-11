from pharmeazor.answer.parse import (
    ParsedAnswer,
    build_prompt,
    check_quotes,
    parse_answer,
)
from pharmeazor.retrieve.base import Hit

HITS = [
    Hit(passage_id="p1", doc_id="d1", page=2, score=1.0, text="Dose max 3 g par jour."),
    Hit(passage_id="p2", doc_id="d2", page=5, score=0.5, text="Autre texte fictif."),
]


def test_parse_valid_json():
    raw = (
        '{"answer": "ok", "citations": [{"doc_id": "d1", "page": 2, "quote": "x"}], '
        '"refusal": null}'
    )
    p = parse_answer(raw)
    assert p.error is None and p.answer == "ok" and len(p.citations) == 1


def test_parse_fenced_json():
    p = parse_answer('```json\n{"answer": "a", "citations": [], "refusal": "non"}\n```')
    assert p.error is None and p.refusal == "non"


def test_parse_invalid_json_reports_error():
    assert parse_answer("pas du json").error is not None


def test_parse_wrong_types():
    assert parse_answer('{"answer": 3, "citations": []}').error is not None
    assert parse_answer('{"answer": "a", "citations": ["x"]}').error is not None
    assert parse_answer("[1]").error is not None


def test_quote_found():
    p = ParsedAnswer(answer="a", citations=[{"doc_id": "d1", "page": 2, "quote": "Dose max 3 g"}])
    assert check_quotes(p, HITS) == []


def test_quote_not_found():
    p = ParsedAnswer(answer="a", citations=[{"doc_id": "d1", "page": 2, "quote": "Dose max 9 g"}])
    assert len(check_quotes(p, HITS)) == 1


def test_quote_wrong_doc_or_page():
    wrong_doc = ParsedAnswer(answer="a", citations=[{"doc_id": "d2", "quote": "Dose max 3 g"}])
    wrong_page = ParsedAnswer(
        answer="a", citations=[{"doc_id": "d1", "page": 9, "quote": "Dose max 3 g"}]
    )
    assert check_quotes(wrong_doc, HITS)
    assert check_quotes(wrong_page, HITS)


def test_answer_without_citation_is_a_problem():
    assert check_quotes(ParsedAnswer(answer="a"), HITS)


def test_refusal_needs_no_citation():
    assert check_quotes(ParsedAnswer(refusal="hors sujet"), HITS) == []


def test_prompt_contains_ids_and_truncates():
    long_hit = Hit(passage_id="p3", doc_id="d3", page=1, score=0.1, text="z" * 5000)
    prompt = build_prompt("Question fictive ?", [long_hit])
    assert "doc_id=d3 page=1" in prompt
    assert prompt.count("z") == 2000


def test_quote_ignores_whitespace_differences_only():
    hit = Hit(passage_id="p9", doc_id="d9", page=1, score=1.0, text="Dose max\n 3 g\u00a0par jour.")
    ok = ParsedAnswer(
        answer="a", citations=[{"doc_id": "d9", "page": 1, "quote": "Dose max 3 g par jour."}]
    )
    bad = ParsedAnswer(
        answer="a", citations=[{"doc_id": "d9", "page": 1, "quote": "Dose max 4 g par jour."}]
    )
    assert check_quotes(ok, [hit]) == []
    assert check_quotes(bad, [hit])
