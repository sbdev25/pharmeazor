from pharmeazor.extract.finder import REQUIRED_SECTIONS, find_sections
from pharmeazor.extract.models import Section

INTERACTIONS = (
    "4.5. Interactions avec d\u2019autres m\u00e9dicaments et autres formes "
    "d\u2019interactions :\n"
)


def doc(*pages: str) -> str:
    return "".join(f"[[PAGE {n}]]\n{text}" for n, text in enumerate(pages, start=1))


def pieces_of(section: Section) -> list[tuple[int, str]]:
    return [(piece.page, piece.text) for piece in section.pieces]


def test_four_sections_are_cut_exactly_and_stop_at_non_target_headings() -> None:
    text = doc(
        "4.1. Indications th\u00e9rapeutiques :\nIndication text.\n"
        "4.2. Posologie et mode d'administration :\nPosology line one.\n",
        "Posology line two.\n"
        "4.3. Contre-indications :\nContra text.\n"
        "4.4. Mises en garde sp\u00e9ciales et pr\u00e9cautions d'emploi :\nWarnings text.\n"
        + INTERACTIONS
        + "Interaction text.\n"
        "4.6. Fertilit\u00e9, grossesse et allaitement :\nPregnancy text.\n",
    )
    result = find_sections(text, doc_id="d1")
    assert result.doc_id == "d1"
    assert result.not_found == []
    assert result.warnings == []
    assert [s.name for s in result.sections] == list(REQUIRED_SECTIONS)

    indications = result.get("indications")
    assert indications is not None and indications.text == "Indication text.\n"

    posology = result.get("posology")
    assert posology is not None
    assert pieces_of(posology) == [
        (1, "Posology line one.\n"),
        (2, "Posology line two.\n"),
    ]
    assert (posology.heading_page, posology.start_page, posology.end_page) == (1, 1, 2)
    assert posology.matched_heading == "4.2. Posologie et mode d'administration :"
    assert posology.method == "numbered"

    contra = result.get("contraindications")
    assert contra is not None and contra.text == "Contra text.\n"
    interactions = result.get("interactions")
    assert interactions is not None and interactions.text == "Interaction text.\n"


def test_heading_at_end_of_page_gives_body_starting_on_next_page() -> None:
    text = doc(
        "4.1 Indications th\u00e9rapeutiques\n",
        "Body on page 2.\n4.2 Posologie et mode d'administration\nx\n",
    )
    section = find_sections(text, names=("indications",)).get("indications")
    assert section is not None
    assert pieces_of(section) == [(2, "Body on page 2.\n")]
    assert section.heading_page == 1
    assert section.start_page == 2


def test_section_spanning_a_whole_middle_page() -> None:
    text = doc(
        "4.2 Posologie et mode d'administration\nA\n",
        "Whole middle page.\n",
        "B\n4.3 Contre-indications\nC\n",
    )
    section = find_sections(text, names=("posology",)).get("posology")
    assert section is not None
    assert pieces_of(section) == [(1, "A\n"), (2, "Whole middle page.\n"), (3, "B\n")]
    assert "[[PAGE" not in section.text


def test_missing_sections_are_reported_as_not_found() -> None:
    text = doc(
        "4.1 Indications th\u00e9rapeutiques\nA\n4.3 Contre-indications\nB\n4.4 "
        "Mises en garde sp\u00e9ciales et pr\u00e9cautions d'emploi\nC\n"
    )
    result = find_sections(text)
    assert [s.name for s in result.sections] == ["indications", "contraindications"]
    assert result.not_found == ["posology", "interactions"]
    assert result.warnings == []


def test_last_section_runs_to_the_end_with_a_warning() -> None:
    text = doc(INTERACTIONS + "last words\n")
    result = find_sections(text, names=("interactions",))
    section = result.get("interactions")
    assert section is not None and section.text == "last words\n"
    assert result.warnings == [
        "interactions: no heading follows; section runs to the end of the document"
    ]


def test_text_without_page_markers_finds_nothing() -> None:
    result = find_sections("4.1 Indications th\u00e9rapeutiques\nA\n")
    assert result.sections == []
    assert result.not_found == list(REQUIRED_SECTIONS)
    assert len(result.warnings) == 1
    assert "no page markers" in result.warnings[0]


def test_text_before_the_first_marker_is_flagged() -> None:
    text = "preamble\n" + doc("4.1 Indications th\u00e9rapeutiques\nA\n4.2 Posologie\nx\n")
    result = find_sections(text, names=("indications",))
    assert result.get("indications") is not None
    assert "text before the first page marker was ignored" in result.warnings


def test_ambiguous_target_is_not_found_with_a_warning() -> None:
    heading = "4.2 Posologie et mode d'administration\n"
    text = doc("4.1 Indications th\u00e9rapeutiques\nA\n" + heading + "a\n" + heading + "b\n")
    result = find_sections(text)
    assert "posology" in result.not_found
    assert result.get("posology") is None
    assert result.get("indications") is not None
    posology_warnings = [w for w in result.warnings if w.startswith("posology:")]
    assert len(posology_warnings) == 1


def test_ambiguity_of_an_unrequested_name_adds_no_warning() -> None:
    heading = "4.8 Effets ind\u00e9sirables\n"
    text = doc("4.1 Indications th\u00e9rapeutiques\nA\n" + heading + "x\n" + heading + "y\n")
    result = find_sections(text, names=("indications",))
    assert result.get("indications") is not None
    assert result.warnings == []


def test_adverse_effects_found_only_when_requested() -> None:
    text = doc("4.8. Effets ind\u00e9sirables :\nEffect text.\n4.9. Surdosage\nx\n")
    assert find_sections(text).get("adverse_effects") is None
    result = find_sections(text, names=("adverse_effects",))
    section = result.get("adverse_effects")
    assert section is not None and section.text == "Effect text.\n"


def test_unnumbered_titles_and_inner_subheading() -> None:
    text = doc(
        "Indications th\u00e9rapeutiques\nA\n"
        "Posologie et mode d'administration\nPosologie\nB\n"
        "Contre-indications\nC\n"
        "Interactions avec d'autres m\u00e9dicaments et autres formes d'interactions\nD\n"
        "Fertilit\u00e9, grossesse et allaitement\nE\n"
    )
    result = find_sections(text)
    assert result.not_found == []
    assert all(s.method == "title" for s in result.sections)
    posology = result.get("posology")
    assert posology is not None and posology.text == "Posologie\nB\n"


def test_empty_body_is_found_with_a_warning() -> None:
    text = doc("4.1 Indications th\u00e9rapeutiques\n4.2 Posologie et mode d'administration\nx\n")
    result = find_sections(text, names=("indications",))
    section = result.get("indications")
    assert section is not None
    assert section.pieces == []
    assert section.start_page == section.end_page == 1
    assert result.warnings == ["indications: heading found but the section body is empty"]


def test_original_wording_is_preserved_exactly() -> None:
    body = "Mot coup\u00e9 en fin de li-\ngne, espaces finaux   \n\n  ligne indent\u00e9e\n"
    text = doc("4.1 Indications th\u00e9rapeutiques\n" + body + "4.2 Posologie\nx\n")
    section = find_sections(text, names=("indications",)).get("indications")
    assert section is not None
    assert section.text == body


def test_repeated_names_are_collapsed() -> None:
    text = doc("4.2 Posologie et mode d'administration\nA\n4.3 Contre-indications\nB\n")
    result = find_sections(text, names=("posology", "posology"))
    assert [s.name for s in result.sections] == ["posology"]


def test_split_number_line_is_not_left_in_the_previous_section() -> None:
    text = doc(
        "4.1.\nIndications th\u00e9rapeutiques\nA\n" "4.2.\nPosologie et mode d'administration\nB\n"
    )
    result = find_sections(text, names=("indications", "posology"))
    indications = result.get("indications")
    posology = result.get("posology")
    assert indications is not None and indications.text == "A\n"
    assert posology is not None and posology.text == "B\n"
    assert posology.matched_heading == "Posologie et mode d'administration"


def test_body_without_digits_is_cut_exactly_and_no_number_is_added() -> None:
    body = "Se conformer \u00e0 l'avis du m\u00e9decin.\n"
    text = doc("4.2 Posologie et mode d'administration\n" + body + "4.3 Contre-indications\nC\n")
    result = find_sections(text, names=("posology",))
    section = result.get("posology")
    assert section is not None
    assert section.text == body
    assert not any(char.isdigit() for char in section.text)
    assert result.not_found == []


def test_repeated_non_target_heading_still_ends_the_target_section() -> None:
    heading = "4.8 Effets ind\u00e9sirables\n"
    text = doc(
        "4.2 Posologie et mode d'administration\nPosology body.\n"
        + heading
        + "x\n"
        + heading
        + "y\n"
    )
    result = find_sections(text, names=("posology",))
    section = result.get("posology")
    assert section is not None
    assert section.text == "Posology body.\n"
    assert result.not_found == []
