from pathlib import Path

import pytest

from pharmeazor.convert import ansm_cli

CSV_TEXT = "drug_a,note\nCAF\u00c9,\u00e9\n"


class _FakeReport:
    def summary_lines(self) -> list[str]:
        return ["rows: 2"]


def _fake_parse(*args: object, **kwargs: object) -> tuple[list[str], _FakeReport]:
    return ["row1", "row2"], _FakeReport()


@pytest.fixture(autouse=True)
def _stub_parser(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ansm_cli, "parse_ansm_pdf", _fake_parse)
    monkeypatch.setattr(ansm_cli, "rows_to_csv_text", lambda rows: CSV_TEXT)


def _argv(pdf: Path, out: Path) -> list[str]:
    return [
        "--pdf",
        str(pdf),
        "--out",
        str(out),
        "--source-url",
        "https://example.org/x",
        "--downloaded-at",
        "2026-11-13",
        "--allow-in-repo",
    ]


def test_refuses_out_equal_to_pdf(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = tmp_path / "ansm.pdf"
    pdf.write_bytes(b"%PDF original")
    assert ansm_cli.main(_argv(pdf, pdf)) == 2
    assert pdf.read_bytes() == b"%PDF original"
    assert "same file" in capsys.readouterr().err


def test_refuses_out_that_is_an_alias_of_the_pdf(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pdf = tmp_path / "ansm.pdf"
    pdf.write_bytes(b"%PDF original")
    (tmp_path / "sub").mkdir()
    alias = tmp_path / "sub" / ".." / "ansm.pdf"
    assert ansm_cli.main(_argv(pdf, alias)) == 2
    assert pdf.read_bytes() == b"%PDF original"
    assert "same file" in capsys.readouterr().err


def test_refuses_missing_output_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = tmp_path / "ansm.pdf"
    out = tmp_path / "missing" / "out.csv"
    assert ansm_cli.main(_argv(pdf, out)) == 2
    assert not (tmp_path / "missing").exists()
    assert "does not exist" in capsys.readouterr().err


def test_refuses_out_that_is_a_folder(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = tmp_path / "ansm.pdf"
    assert ansm_cli.main(_argv(pdf, tmp_path)) == 2
    assert "folder" in capsys.readouterr().err


def test_writes_utf8_without_bom(tmp_path: Path) -> None:
    pdf = tmp_path / "ansm.pdf"
    out = tmp_path / "out.csv"
    assert ansm_cli.main(_argv(pdf, out)) == 0
    data = out.read_bytes()
    assert not data.startswith(b"\xef\xbb\xbf")
    assert data == CSV_TEXT.encode("utf-8")
