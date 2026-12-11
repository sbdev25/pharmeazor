# tests/test_mark_note_only.py
import runpy
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "mark_note_only.py"


def test_marks_only_selected_rows_once(tmp_path: Path) -> None:
    mark = runpy.run_path(str(SCRIPT))["mark_note_only"]
    path = tmp_path / "d.csv"
    path.write_bytes(b'disagreement_id,reason\r\nD001,"a\r\nb"\r\nD002,c\r\n')
    assert mark(path) == 1
    assert mark(path) == 0
    expected = 'disagreement_id,reason\r\nD001,"a\r\nb"\r\nD002,"Note seule, non compté. c"\r\n'
    assert path.read_bytes() == expected.encode("utf-8")
