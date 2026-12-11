from pharmeazor.retrieve.passages import pharmnet_passages


def test_pharmnet_passages_cut_per_page_and_keep_text():
    text = "[[PAGE 1]]\nFictional first page.\n\n[[PAGE 2]]\nFictional second page."
    passages = pharmnet_passages(text, "doc_test")
    assert [p.page for p in passages] == [1, 2]
    assert passages[0].text == "Fictional first page."
    assert passages[1].text == "Fictional second page."
    assert all(p.section is None for p in passages)
    assert passages[0].passage_id == "doc_test-00001"


def test_pharmnet_passages_empty_text_gives_nothing():
    assert pharmnet_passages("", "doc_test") == []
