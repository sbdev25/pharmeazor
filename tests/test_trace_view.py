"""Tests for the trace panel text. Synthetic traces only."""

from pharmeazor.app.trace_view import trace_lines


def test_steps_are_numbered_in_order():
    lines = trace_lines(
        [
            {"step": "detect", "drug": None, "category": None},
            {"step": "final", "status": "refused"},
        ]
    )
    assert lines == [
        "1. Detection : medicament = aucun, categorie = aucune",
        "2. Statut final : refused",
    ]


def test_retrieve_lists_each_document():
    passage = {"passage_id": "p1", "doc_id": "doc_a", "page": 2}
    lines = trace_lines([{"step": "retrieve", "method": "bm25", "passages": [passage]}])
    assert lines == [
        "1. Recherche : methode = bm25",
        "    document doc_a, page 2, passage p1",
    ]


def test_failed_number_check_names_the_numbers():
    step = {"step": "tool:check_numbers", "ok": False, "unsupported": ["8", "21"]}
    assert trace_lines([step]) == ["1. Outil check_numbers : echec (nombres non retrouves : 8, 21)"]


def test_cached_and_new_model_replies_differ():
    cached = trace_lines([{"step": "llm", "cached": True}])
    new = trace_lines([{"step": "llm", "cached": False}])
    assert cached == ["1. Modele : reponse en cache"]
    assert new == ["1. Modele : nouvel appel"]


def test_rules_and_gates():
    lines = trace_lines(
        [
            {"step": "gate", "name": "quote_in_passage", "ok": True},
            {"step": "rules", "applied": ["R4", "R7"]},
        ]
    )
    assert lines == ["1. Controle quote_in_passage : OK", "2. Regles appliquees : R4, R7"]


def test_unknown_step_is_still_shown():
    assert trace_lines([{"step": "tool:new", "ok": True}]) == ["1. tool:new : ok = True"]
