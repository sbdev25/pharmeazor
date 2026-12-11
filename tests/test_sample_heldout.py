import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sample_heldout.py"
spec = importlib.util.spec_from_file_location("sample_heldout", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
draw_heldout = module.draw_heldout


def test_excluded_pages_are_never_drawn():
    counts = {"aaa": 5, "bbb": 3}
    exclude = {("aaa", 1), ("aaa", 2), ("bbb", 1)}
    drawn = draw_heldout(counts, exclude, 5, seed=1)
    assert len(drawn) == 5
    assert not set(drawn) & exclude


def test_same_seed_same_draw():
    counts = {"aaa": 20, "bbb": 20}
    assert draw_heldout(counts, set(), 6, 7) == draw_heldout(counts, set(), 6, 7)


def test_not_enough_pages_raises():
    with pytest.raises(ValueError):
        draw_heldout({"aaa": 3}, {("aaa", 1)}, 5, 1)
