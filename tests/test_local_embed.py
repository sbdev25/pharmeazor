"""Tests for local encoding with a fake model (no download, no real data)."""

import json

import numpy as np
import pytest

from pharmeazor.answer.local_embed import build_vectors, load_index


class FakeModel:
    def __init__(self) -> None:
        self.seen: list[str] = []

    def encode(self, texts, **kwargs):
        self.seen += texts
        rows = [[1.0, 0.0] if "alpha" in t else [0.0, 1.0] for t in texts]
        return np.array(rows, dtype=np.float32)


def _write(path, texts) -> None:
    rows = [
        {"passage_id": f"p{i}", "doc_id": "d", "page": 1, "text": t} for i, t in enumerate(texts)
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")


def test_build_then_search_a_new_question(tmp_path) -> None:
    passages = tmp_path / "passages.jsonl"
    _write(passages, ["beta", "alpha"])
    model = FakeModel()
    assert build_vectors(passages, tmp_path, model) == 2
    hits = load_index(passages, tmp_path, model).search("about alpha", k=1)
    assert hits[0].passage_id == "p1"
    assert model.seen == ["passage: beta", "passage: alpha", "query: about alpha"]


def test_changed_passages_file_is_rejected(tmp_path) -> None:
    passages = tmp_path / "passages.jsonl"
    _write(passages, ["beta", "alpha"])
    build_vectors(passages, tmp_path, FakeModel())
    _write(passages, ["beta", "gamma"])
    with pytest.raises(ValueError):
        load_index(passages, tmp_path, FakeModel())
