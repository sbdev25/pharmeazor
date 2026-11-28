# tests/test_compare_retrieval.py
"""Tests for the fusion helper of scripts/compare_retrieval.py (synthetic data only)."""

from scripts.compare_retrieval import rrf


def test_rrf_puts_passage_found_by_both_rankings_first() -> None:
    fused = rrf([["a", "b", "c"], ["d", "b", "e"]])
    assert fused[0] == "b"


def test_rrf_keeps_every_passage_once() -> None:
    fused = rrf([["a", "b"], ["b", "c"]])
    assert sorted(fused) == ["a", "b", "c"]


def test_rrf_single_ranking_keeps_its_order() -> None:
    assert rrf([["x", "y", "z"]]) == ["x", "y", "z"]
