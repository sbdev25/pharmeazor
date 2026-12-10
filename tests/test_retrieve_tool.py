"""Tests for the retrieval tool. No real data: loaders are replaced."""

import pytest

from pharmeazor.answer import retrieve_tool as rt


class FakeRetriever:
    def __init__(self, name):
        self.name = name


@pytest.fixture
def fake_loaders(monkeypatch):
    seen = {}

    def from_files(**kwargs):
        seen.update(kwargs)
        return FakeRetriever("emb")

    monkeypatch.setattr(rt.Bm25Retriever, "from_file", lambda path: FakeRetriever("bm25"))
    monkeypatch.setattr(rt.EmbeddingIndex, "from_files", from_files)
    monkeypatch.setattr(rt, "HybridRetriever", lambda parts: parts)
    return seen


def make_vector_files(folder, query_tag=None):
    for path in rt.vector_files(folder, query_tag).values():
        path.write_bytes(b"")


def test_unknown_method_is_refused():
    with pytest.raises(ValueError):
        rt.build_retriever("graph")


def test_bm25_needs_no_vectors(tmp_path, fake_loaders):
    assert rt.build_retriever("bm25", cache=tmp_path).name == "bm25"


@pytest.mark.parametrize("method", ["embeddings", "hybrid"])
def test_missing_vectors_are_named(tmp_path, fake_loaders, method):
    with pytest.raises(FileNotFoundError, match="meta_"):
        rt.build_retriever(method, cache=tmp_path)


def test_embeddings_receive_the_vector_files(tmp_path, fake_loaders):
    make_vector_files(tmp_path)
    assert rt.build_retriever("embeddings", cache=tmp_path).name == "emb"
    assert fake_loaders["meta_path"].parent == tmp_path


def test_hybrid_combines_bm25_and_embeddings(tmp_path, fake_loaders):
    make_vector_files(tmp_path)
    parts = rt.build_retriever("hybrid", cache=tmp_path)
    assert [p.name for p in parts] == ["bm25", "emb"]


def test_query_tag_changes_only_the_question_files(tmp_path):
    default = rt.vector_files(tmp_path)
    other = rt.vector_files(tmp_path, "other")
    changed = {k for k in default if default[k] != other[k]}
    assert changed == {"query_vectors_path", "query_ids_path"}
