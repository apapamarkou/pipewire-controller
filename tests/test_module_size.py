"""Requirement 7.2: no module exceeds 500 lines (theme.py excepted)."""

from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "pipewire_controller"
LIMIT = 500


def test_no_module_exceeds_line_limit():
    too_long = {
        str(p.relative_to(SRC)): n
        for p in SRC.rglob("*.py")
        if p.name != "theme.py" and (n := len(p.read_text().splitlines())) > LIMIT
    }
    assert not too_long, too_long
