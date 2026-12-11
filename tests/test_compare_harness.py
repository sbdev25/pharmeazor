"""Test the detected rows of scripts/compare_harness.py with fake objects."""

from pharmeazor.retrieve.base import Hit
from scripts.compare_harness import print_table


class FakeRetriever:
    name = "fake"

    def search(self, query, k=3, *, drug=None, category=None):
        return [Hit(passage_id="p1", doc_id="d", page=1, score=1.0, text="a")]


class FakeDetector:
    def __init__(self):
        self.n_calls = 0
        self.n_unfiltered = 0

    def __call__(self, question):
        self.n_calls += 1
        self.n_unfiltered += 1
        return None, None


def test_detected_row_reports_unfiltered_count(capsys):
    qs = [{"id": "a", "question": "q", "drugs": [], "category": "x", "reference_passage": ["p1"]}]
    print_table(FakeRetriever(), qs, "development", 3, FakeDetector())
    out = capsys.readouterr().out
    assert "fake | detected | oracle filter: no | development | n=1" in out
    assert "ran without a drug filter on 1 of 1 questions" in out


def test_per_question_lines_are_printed(capsys):
    qs = [{"id": "a", "question": "q", "drugs": [], "category": "x", "reference_passage": ["p1"]}]
    print_table(FakeRetriever(), qs, "development", 3, None, per_question=True)
    out = capsys.readouterr().out
    assert "  a refs=1 top1=1 top3=1" in out


def test_query_tag_selects_query_vector_files(monkeypatch, tmp_path):
    import scripts.compare_harness as ch

    seen = {}

    class FakeIndex:
        name = "fakeidx"

        @classmethod
        def from_files(cls, **kw):
            seen.update(kw)
            return cls()

    monkeypatch.setattr(ch, "EmbeddingIndex", FakeIndex)
    monkeypatch.setattr(ch.Bm25Retriever, "from_file", classmethod(lambda cls, p: FakeRetriever()))
    ch.build_retrievers("p.jsonl", "q.jsonl", tmp_path, "heldout_tag")
    assert seen["query_vectors_path"] == tmp_path / "questions_heldout_tag.npy"
    assert seen["query_ids_path"] == tmp_path / "question_ids_heldout_tag.json"
    assert seen["vectors_path"] == tmp_path / f"passages_{ch.TAG}.npy"
    assert seen["meta_path"] == tmp_path / f"meta_{ch.TAG}.json"
