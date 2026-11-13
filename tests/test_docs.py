"""Specs moved to docs/specs/done/ have every acceptance criterion ticked."""

from pathlib import Path

DONE = Path(__file__).parent.parent / "docs" / "specs" / "done"


def test_done_specs_have_no_unticked_criteria():
    unticked = [
        f"{p.name}: {line.strip()}"
        for p in DONE.glob("*.md")
        for line in p.read_text().splitlines()
        if "[ ]" in line
    ]
    assert not unticked, unticked
