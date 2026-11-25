from pharmeazor.convert.relevance import (
    MIN_CONTENT_CHARS,
    NOT_RELEVANT,
    RELEVANT,
    UNREADABLE,
    classify_page,
    evaluate,
)


def test_empty_or_blank_page_is_unreadable():
    assert classify_page("").label == UNREADABLE
    assert classify_page("  \n\t ").label == UNREADABLE


def test_short_page_without_section_words_is_not_relevant():
    decision = classify_page("Fictional header Page: 3/3 Date : Date : Date :")
    assert decision.label == NOT_RELEVANT
    assert "short page" in decision.reason


def test_short_page_with_section_word_is_relevant():
    decision = classify_page("4. Contre-indications : fictional text.")
    assert decision.label == RELEVANT
    assert decision.reason == "section title word found"


def test_section_words_are_case_and_hyphen_insensitive():
    assert classify_page("POSOLOGIE fictional").label == RELEVANT
    assert classify_page("contre indication fictional").label == RELEVANT


def test_long_page_without_section_words_is_relevant():
    text = "lorem ipsum " * (MIN_CONTENT_CHARS // 6)
    assert classify_page(text).label == RELEVANT


def test_whitespace_is_ignored_when_measuring_length():
    padded = "x" + " " * 1000 + "y"
    assert classify_page(padded).label == NOT_RELEVANT


def test_evaluate_counts_and_excludes_unreadable():
    pairs = [
        (RELEVANT, RELEVANT),
        (RELEVANT, RELEVANT),
        (RELEVANT, NOT_RELEVANT),
        (NOT_RELEVANT, RELEVANT),
        (NOT_RELEVANT, NOT_RELEVANT),
        (UNREADABLE, RELEVANT),
    ]
    scores = evaluate(pairs)
    assert (scores["tp"], scores["fp"], scores["fn"], scores["tn"]) == (2, 1, 1, 1)
    assert scores["excluded"] == 1
    assert scores["precision"] == 2 / 3
    assert scores["recall"] == 2 / 3


def test_evaluate_without_positive_pages_does_not_divide_by_zero():
    scores = evaluate([(NOT_RELEVANT, NOT_RELEVANT)])
    assert scores["precision"] == 0.0 and scores["recall"] == 0.0
