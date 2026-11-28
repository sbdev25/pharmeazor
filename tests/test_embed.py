# tests/test_embed.py
"""Tests for embedding retrieval on small synthetic vectors (no model, no real data)."""

import json

import numpy as np
import pytest

from pharmeazor.retrieve.embed import EmbeddingIndex


def _passages() -> list[dict]:
    base = {"doc_id": "d", "page": 1, "section": None, "source_name": "anpp"}
    return [
        {**base, "passage_id": "p0", "text": "a", "drug_name": "alpha"},
        {**base, "passage_id": "p1", "text": "b", "drug_name": "beta"},
        {**base, "passage_id": "p2", "text": "c", "drug_name": "alpha"},
    ]


def _index() -> EmbeddingIndex:
    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [0.8, 0.6]], dtype=np.float32)
    queries = {"q1": np.array([1.0, 0.0], dtype=np.float32)}
    return EmbeddingIndex(_passages(), vectors, queries)


def test_top_k_is_ordered_by_cosine() -> None:
    hits = _index().search("q1", k=2)
    assert [h.passage_id for h in hits] == ["p0", "p2"]
    assert hits[0].score == pytest.approx(1.0)


def test_drug_filter_restricts_pool() -> None:
    hits = _index().search("q1", k=3, drug="beta")
    assert [h.passage_id for h in hits] == ["p1"]


def test_unknown_query_raises() -> None:
    with pytest.raises(KeyError):
        _index().search("never encoded")


def test_from_files_rejects_id_mismatch(tmp_path) -> None:
    p = tmp_path / "passages.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in _passages()), encoding="utf-8")
    np.save(tmp_path / "pv.npy", np.zeros((3, 2), dtype=np.float32))
    np.save(tmp_path / "qv.npy", np.zeros((1, 2), dtype=np.float32))
    (tmp_path / "pids.json").write_text(json.dumps(["p0", "p1", "WRONG"]), encoding="utf-8")
    (tmp_path / "qids.json").write_text(json.dumps(["q1"]), encoding="utf-8")
    (tmp_path / "q.jsonl").write_text(json.dumps({"id": "q1", "question": "x"}), encoding="utf-8")
    with pytest.raises(ValueError):
        EmbeddingIndex.from_files(
            p, tmp_path / "pv.npy", tmp_path / "pids.json",
            tmp_path / "qv.npy", tmp_path / "qids.json", tmp_path / "q.jsonl",
        )  # fmt: skip


def test_encoder_used_for_unknown_query_with_prefix() -> None:
    seen: list[str] = []

    def fake_encoder(text: str) -> np.ndarray:
        seen.append(text)
        return np.array([0.0, 5.0], dtype=np.float32)  # not normalised on purpose

    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [0.8, 0.6]], dtype=np.float32)
    idx = EmbeddingIndex(_passages(), vectors, {}, query_encoder=fake_encoder)
    hits = idx.search("new question", k=1)
    assert seen == ["query: new question"]
    assert hits[0].passage_id == "p1"
    assert hits[0].score == pytest.approx(1.0)


def test_precomputed_vector_wins_over_encoder() -> None:
    def boom(_: str) -> np.ndarray:
        raise AssertionError("encoder must not be called")

    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [0.8, 0.6]], dtype=np.float32)
    queries = {"q1": np.array([1.0, 0.0], dtype=np.float32)}
    idx = EmbeddingIndex(_passages(), vectors, queries, query_encoder=boom)
    assert idx.search("q1", k=1)[0].passage_id == "p0"
