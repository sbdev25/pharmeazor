"""Tests for the base retriever choice, with a fake model."""

import json

import numpy as np
import pytest

from pharmeazor.answer.base_retriever import build_base
from pharmeazor.answer.local_embed import build_vectors


class FakeModel:
    def encode(self, texts, **kwargs):
        rows = [[1.0, 0.0] if "alpha" in t else [0.0, 1.0] for t in texts]
        return np.array(rows, dtype=np.float32)


def test_each_method_searches(tmp_path) -> None:
    passages = tmp_path / "passages.jsonl"
    rows = [
        {"passage_id": f"p{i}", "doc_id": "d", "page": 1, "text": t}
        for i, t in enumerate(["beta", "alpha", "gamma"])
    ]
    passages.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    build_vectors(passages, tmp_path, FakeModel())
    for method in ("bm25", "embeddings", "hybrid"):
        retriever = build_base(method, passages, tmp_path, FakeModel)
        assert retriever.search("alpha", k=1)[0].passage_id == "p1"


def test_unknown_method_is_rejected(tmp_path) -> None:
    with pytest.raises(ValueError):
        build_base("graph", tmp_path / "none.jsonl")
