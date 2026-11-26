from pharmeazor.retrieve.passages import dailymed_passages

SAMPLE = "[[PAGE 1]]\nFictional label, page one.\n\n[[PAGE 2]]\nFictional label, page two."


def test_dailymed_passages_cut_per_page_and_keep_text():
    passages = dailymed_passages(SAMPLE, "doc_test")
    assert [p.page for p in passages] == [1, 2]
    assert passages[0].text == "Fictional label, page one."
    assert passages[1].text == "Fictional label, page two."
    assert all(p.section is None for p in passages)


def test_dailymed_passages_ids_are_numbered_per_document():
    passages = dailymed_passages(SAMPLE, "doc_test")
    assert [p.passage_id for p in passages] == ["doc_test-00001", "doc_test-00002"]


def test_dailymed_passages_locator_says_dailymed():
    passages = dailymed_passages(SAMPLE, "doc_test")
    assert passages[0].locator == "page=1; no section detection (dailymed)"


def test_dailymed_passages_empty_text_gives_nothing():
    assert dailymed_passages("", "doc_test") == []
