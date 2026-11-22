import pytest

from pharmeazor.extract.headings import normalize_title, parse_heading_line


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Contre-indications", "contre-indications"),
        ("Indications th\u00e9rapeutiques :", "indications therapeutiques"),
        ("INDICATIONS THERAPEUTIQUES", "indications therapeutiques"),
        ("Posologie et mode d\u2019administration", "posologie et mode d'administration"),
        ("Indications th\u00e9rapeutiques \u00a0:  ", "indications therapeutiques"),
        ("", ""),
    ],
)
def test_normalize_title(raw: str, expected: str) -> None:
    assert normalize_title(raw) == expected


def test_accented_and_unaccented_titles_match() -> None:
    assert normalize_title("Indications th\u00e9rapeutiques") == normalize_title(
        "INDICATIONS THERAPEUTIQUES"
    )


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (
            "4.2. Posologie et mode d'administration :",
            ("4.2", "posologie et mode d'administration"),
        ),
        (
            "4.2 Posologie et mode d\u2019administration",
            ("4.2", "posologie et mode d'administration"),
        ),
        ("  4.3. Contre-indications :  ", ("4.3", "contre-indications")),
        ("Contre-indications", (None, "contre-indications")),
        ("Posologie", (None, "posologie")),
        ("(voir rubrique 4.5)", (None, "(voir rubrique 4.5)")),
        ("", (None, "")),
    ],
)
def test_parse_heading_line(line: str, expected: tuple[str | None, str]) -> None:
    assert parse_heading_line(line) == expected


def test_bare_keyword_differs_from_full_title() -> None:
    _, bare = parse_heading_line("Posologie")
    _, full = parse_heading_line("Posologie et mode d'administration")
    assert bare != full


def test_body_line_with_decimal_parses_as_numbered() -> None:
    # Documents a known limit: the splitter must validate (number, title) pairs.
    number, title = parse_heading_line("2.5 mg une fois par jour")
    assert number == "2.5"
    assert title == "mg une fois par jour"
