import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"app/ui/tokens.py"}


def test_no_colour_literals_outside_tokens():
    offenders = []
    for path in (ROOT / "app").rglob("*"):
        if path.suffix not in {".py", ".css"} or not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        if rel in ALLOWED:
            continue
        if re.search(r"#[0-9A-Fa-f]{6}\b", path.read_text("utf-8")):
            offenders.append(rel)
    assert not offenders, f"move colours to app/ui/tokens.py: {offenders}"
