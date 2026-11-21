import pytest

from pharmeazor.extract.candidates import find_candidates, resolve_candidates
from pharmeazor.extract.heading_table import HEADING_TABLE
from pharmeazor.extract.headings import normalize_title

INTERACTIONS_TITLE = (
    "Interactions avec d\u2019autres m\u00e9dicaments et autres formes " "d\u2019interactions"
)


def test_numbered_heading_offsets_cut_the_original_text() -> None:
    text = "intro\n4.2. Posologie et mode d'administration :\nbody\n"
    [candidate] = find_candidates({1: text})
    assert candidate.entry.name == "posology"
    assert candidate.method == "numbered"
    assert candidate.title_exact
    assert candidate.page == 1
    assert candidate.raw_line == "4.2. Posologie et mode d'administration :"
    assert text[candidate.heading_start : candidate.body_start] == (
        "4.2. Posologie et mode d'administration :\n"
    )
    assert text[candidate.body_start :] == "body\n"


def test_unnumbered_full_title_is_found_by_title() -> None:
    [candidate] = find_candidates({4: INTERACTIONS_TITLE + "\ntext\n"})
    assert candidate.entry.name == "interactions"
    assert candidate.method == "title"
    assert candidate.title_exact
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
    ("line", "number", "name"),
    [
        ("4.5. Interactions m\u00e9dicamenteuses et autres :", "4.5", "interactions"),
        ("4.5 INTERACTIONS MEDICAMENTEUSES ET AUTRES :", "4.5", "interactions"),
        ("4.6. Grossesse et allaitement :", "4.6", None),
        ("4.6 Fertilit\u00e9 Grossesse et allaitement :", "4.6", None),
        (
            "4.9 Surdosage (sympt\u00f4mes, conduites d\u2019urgence, antidote)",
            "4.9",
            None,
        ),
        (
            "4.4. Mises en garde sp\u00e9ciales et pr\u00e9cautions "
            "particuli\u00e8res d'emploi :",
            "4.4",
            None,
        ),
    ],
)
def test_numbered_variant_matches_on_stem(line: str, number: str, name: str | None) -> None:
    [candidate] = find_candidates({1: line + "\n"})
    assert candidate.entry.number == number
    assert candidate.entry.name == name
    assert candidate.method == "numbered"
    assert not candidate.title_exact


@pytest.mark.parametrize(
    "line",
    [
        "Posologie",
        "4.4 Posologie et mode d'administration",
        "2.5 mg une fois par jour",
        "4.5 mg une fois par jour",
        "Voir la rubrique 4.2 Posologie et mode d'administration",
        "Interactions m\u00e9dicamenteuses et autres :",
        "Grossesse et allaitement :",
        "",
    ],
)
def test_non_headings_are_ignored(line: str) -> None:
    assert find_candidates({1: line + "\n"}) == []


def test_table_numbers_and_titles_are_unique_and_normalised() -> None:
    numbers = [entry.number for entry in HEADING_TABLE]
    titles = [entry.title for entry in HEADING_TABLE]
    assert len(numbers) == len(set(numbers))
    assert len(titles) == len(set(titles))
    for entry in HEADING_TABLE:
        assert normalize_title(entry.title) == entry.title
        assert all(normalize_title(stem) == stem for stem in entry.stems)
        assert entry.title.startswith(entry.stems), entry.number


def test_table_covers_the_four_required_targets() -> None:
    names = {entry.name for entry in HEADING_TABLE}
    assert {"indications", "contraindications", "posology", "interactions"} <= names


def resolved(text: str):  # type: ignore[no-untyped-def]
    return resolve_candidates(find_candidates({1: text}))


def test_numbered_candidate_beats_title_only() -> None:
    text = "4.8. Effets ind\u00e9sirables\nx\nEffets ind\u00e9sirables\ny\n"
    result = resolved(text)
    assert [c.method for c in result.candidates] == ["numbered"]
    assert result.ambiguous == {}
    assert result.warnings == []


def test_two_numbered_target_candidates_are_ambiguous() -> None:
    heading = "4.2 Posologie et mode d'administration\n"
    result = resolved(heading + "a\n" + heading + "b\n")
    assert list(result.ambiguous) == ["posology"]
    assert len(result.candidates) == 2
    assert len(result.warnings) == 1
    assert "posology" in result.warnings[0]
    assert "p1 numbered" in result.warnings[0]


def test_two_title_only_target_candidates_are_ambiguous() -> None:
    result = resolved("Contre-indications\na\nContre-indications\nb\n")
    assert list(result.ambiguous) == ["contraindications"]
    assert len(result.warnings) == 1


def test_duplicate_boundary_heading_is_not_ambiguous() -> None:
    heading = "4.4 Mises en garde sp\u00e9ciales et pr\u00e9cautions d'emploi\n"
    result = resolved(heading + "a\n" + heading + "b\n")
    assert result.ambiguous == {}
    assert result.warnings == []
    assert len(result.candidates) == 2


def test_without_duplicates_nothing_is_dropped() -> None:
    text = "4.1 Indications th\u00e9rapeutiques\na\n4.3 Contre-indications\nb\n"
    found = find_candidates({1: text})
    result = resolve_candidates(found)
    assert result.candidates == found
    assert result.ambiguous == {}
    assert result.warnings == []


def test_lone_number_line_above_a_title_moves_heading_start() -> None:
    text = "intro\n4.2.\nPosologie et mode d'administration\nbody\n"
    [candidate] = find_candidates({1: text})
    assert candidate.method == "title"
    assert candidate.raw_line == "Posologie et mode d'administration"
    assert text[candidate.heading_start : candidate.body_start] == (
        "4.2.\nPosologie et mode d'administration\n"
    )
    assert text[candidate.body_start :] == "body\n"


def test_lone_number_that_does_not_match_the_heading_is_ignored() -> None:
    text = "4.7.\nContre-indications\nbody\n"
    [candidate] = find_candidates({1: text})
    assert text[candidate.heading_start :].startswith("Contre-indications")


def test_lone_number_separated_by_a_blank_line_is_not_used() -> None:
    text = "4.2.\n\nPosologie et mode d'administration\nbody\n"
    [candidate] = find_candidates({1: text})
    assert text[candidate.heading_start :].startswith("Posologie")


def test_numbered_heading_ignores_a_number_line_above_it() -> None:
    text = "4.2.\n4.2. Posologie et mode d'administration :\nbody\n"
    [candidate] = find_candidates({1: text})
    assert candidate.method == "numbered"
    assert text[candidate.heading_start :].startswith("4.2. Posologie")
