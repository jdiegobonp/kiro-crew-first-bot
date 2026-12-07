import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_SUFFIXES = {".py", ".md", ".txt", ".yml", ".yaml", ".csv"}
REGION = re.compile(r"(?<!end)region snippet:([a-z0-9-]+)")
ENDREGION = re.compile(r"endregion snippet:([a-z0-9-]+)")


def _repo_files():
    for path in ROOT.rglob("*"):
        parts = set(path.relative_to(ROOT).parts)
        if parts & {".git", ".venv", ".pytest_cache", ".ruff_cache", "__pycache__", "tests"}:
            continue
        if path.is_file() and (path.suffix in TEXT_SUFFIXES or path.name == "Makefile"):
            yield path


def test_every_snippet_region_is_closed_exactly_once():
    for path in _repo_files():
        text = path.read_text(encoding="utf-8")
        starts = REGION.findall(text)
        ends = ENDREGION.findall(text)
        assert sorted(starts) == sorted(ends), f"unbalanced snippet regions in {path}"
        assert len(set(starts)) == len(starts), f"duplicate region id in {path}"


def test_doctor_status_transcript_shows_gateway_port_5476():
    text = (ROOT / "docs/transcripts/doctor-status.txt").read_text(encoding="utf-8")
    assert "kirocrew doctor" in text
    assert "kirocrew status" in text
    assert "running gateway on port 5476" in text
    assert "gateway: running on port 5476" in text
    assert "$ echo $?\n0\n" in text
