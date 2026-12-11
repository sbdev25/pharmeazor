from pharmeazor.retrieve.bm25 import Bm25Index, tokenize


def test_tokenize_folds_accents_and_keeps_digits():
    assert tokenize("Paracétamol 500 mg, 6.25 mg") == ["paracetamol", "500", "mg", "6.25", "mg"]


def test_top_k_ranks_matching_passage_first():
    passages = [
        {"passage_id": "a", "text": "ibuprofene gel voie locale"},
        {"passage_id": "b", "text": "paracetamol comprime 500 mg posologie adulte"},
        {"passage_id": "c", "text": "amlodipine hypertension arterielle"},
    ]
    index = Bm25Index(passages)
    result = index.top_k("posologie du paracétamol", k=2)
    assert result[0][0]["passage_id"] == "b"
    assert len(result) == 2
