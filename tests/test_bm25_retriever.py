from pharmeazor.retrieve.base import Hit, Retriever
from pharmeazor.retrieve.bm25_retriever import Bm25Retriever


def _p(pid, drug, source, section, text):
    return {
        "passage_id": pid,
        "doc_id": pid.split("-")[0],
        "page": 1,
        "text": text,
        "drug_name": drug,
        "source_name": source,
        "section": section,
    }


PASSAGES = [
    _p("d1-00001", "alpha", "anpp", "contraindications", "alpha hypersensibilite fictive"),
    _p("d1-00002", "alpha", "anpp", "posology", "alpha posologie fictive"),
    _p("d2-00001", "beta", "anpp", "contraindications", "beta allergie fictive"),
    _p("d3-00001", "gamma", "ministry", None, "gamma forme fictive"),
]


def test_adapter_satisfies_the_protocol():
    assert isinstance(Bm25Retriever(PASSAGES), Retriever)


def test_search_returns_hits_best_first():
    hits = Bm25Retriever(PASSAGES).search("hypersensibilite", k=3)
    assert isinstance(hits[0], Hit)
    assert hits[0].passage_id == "d1-00001"
    assert hits[0].text == "alpha hypersensibilite fictive"
    assert hits[0].page == 1
    assert hits[0].doc_id == "d1"


def test_k_limits_the_number_of_hits():
    assert len(Bm25Retriever(PASSAGES).search("fictive", k=1)) == 1


def test_drug_filter_keeps_only_that_drug():
    hits = Bm25Retriever(PASSAGES).search("fictive", k=3, drug="alpha")
    assert {h.passage_id for h in hits} == {"d1-00001", "d1-00002"}


def test_category_filter_uses_the_scope_mapping():
    hits = Bm25Retriever(PASSAGES).search("fictive", k=3, category="contraindications")
    assert {h.passage_id for h in hits} == {"d1-00001", "d2-00001"}


def test_unknown_category_means_no_restriction():
    hits = Bm25Retriever(PASSAGES).search("fictive", k=4, category="not_a_category")
    assert len(hits) == 4
