import pytest

from pharmeazor.extract.candidates import find_candidates
from pharmeazor.extract.heading_table import HEADING_TABLE
from pharmeazor.extract.headings import normalize_title


def test_numbered_heading_offsets_cut_the_original_text() -> None:
    text = "intro\n4.2. Posologie et mode d'administration :\nbody\n"
    [candidate] = find_candidates({1: text})
    assert candidate.entry.name == "posology"
    assert candidate.method == "numbered"
    assert candidate.page == 1
    assert candidate.raw_line == "4.2. Posologie et mode d'administration :"
    assert text[candidate.heading_start : candidate.body_start] == (
        "4.2. Posologie et mode d'administration :\n"
    )
    assert text[candidate.body_start :] == "body\n"


def test_unnumbered_title_is_found_by_title() -> None:
    line = "Interactions avec d\u2019autres m\u00e9dicaments et autres formes d\u2019interactions"
    [candidate] = find_candidates({4: line + "\ntext\n"})
    assert candidate.entry.name == "interactions"
    assert candidate.method == "title"
    assert candidate.page == 4


def test_heading_on_last_line_without_newline() -> None:
    text = "4.1. Indications th\u00e9rapeutiques"
    [candidate] = find_candidates({1: text})
    assert candidate.body_start == len(text)


def test_boundary_only_heading_has_no_target_name() -> None:
    line = "4.4 Mises en garde sp\u00e9ciales et pr\u00e9cautions d'emploi"
    [candidate] = find_candidates({2: line + "\n"})
    assert candidate.entry.name is None


def test_headings_out_of_table_order_are_all_returned_in_document_order() -> None:
    text = (
        "4.5 Interactions avec d'autres m\u00e9dicaments et autres formes "
        "d'interactions\ntext\n"
        "4.2 Posologie et mode d'administration\nmore\n"
    )
    names = [c.entry.name for c in find_candidates({1: text})]
    assert names == ["interactions", "posology"]


def test_candidates_follow_page_order() -> None:
    pages = {
        3: "Contre-indications\nx\n",
        2: "Posologie et mode d'administration\ny\n",
    }
    assert [c.page for c in find_candidates(pages)] == [2, 3]


@pytest.mark.parametrize(
    "line",
    [
        "Posologie",
        "4.4 Posologie et mode d'administration",
        "2.5 mg une fois par jour",
        "Voir la rubrique 4.2 Posologie et mode d'administration",
        "",
    ],
)
def test_non_headings_are_ignored(line: str) -> None:
    assert find_candidates({1: line + "\n"}) == []


def test_table_has_unique_numbers_and_normalised_titles() -> None:
    numbers = [entry.number for entry in HEADING_TABLE]
    titles = [entry.title for entry in HEADING_TABLE]
    assert len(numbers) == len(set(numbers))
    assert len(titles) == len(set(titles))
    assert all(normalize_title(title) == title for title in titles)


def test_table_covers_the_four_required_targets() -> None:
    names = {entry.name for entry in HEADING_TABLE}
    assert {"indications", "contraindications", "posology", "interactions"} <= names
