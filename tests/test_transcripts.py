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


def test_doctor_status_transcript_follows_the_a4_contract():
    text = (ROOT / "docs/transcripts/doctor-status.txt").read_text(encoding="utf-8")
    doctor = text.index("$ kirocrew doctor")
    status = text.index("$ kirocrew status")
    check = text.index("$ make check-gateway")
    assert doctor < status < check, "order is doctor, status, then make check-gateway"
    doctor_part, status_part, check_part = text[doctor:status], text[status:check], text[check:]
    assert "http://localhost:5476" in doctor_part
    assert "$ echo $?\n0\n" in doctor_part
    assert "Kiro Crew v" in status_part and "Uptime:" in status_part
    assert "5476" not in status_part, "kirocrew status does not print a port"
    assert "gateway: running on port 5476" in check_part


def test_doctor_status_transcript_is_a_finished_clean_capture():
    text = (ROOT / "docs/transcripts/doctor-status.txt").read_text(encoding="utf-8")
    assert "NEEDS HUMAN CAPTURE" not in text
    assert "/Users/" not in text and "/home/" not in text
    assert "signed in" in text
    assert not re.search(r"(?i)token[:=]\s*\S{8,}|secret[:=]|bearer\s", text)


def test_doctor_status_transcript_discloses_reordering_and_trims():
    lines = (ROOT / "docs/transcripts/doctor-status.txt").read_text(encoding="utf-8").splitlines()
    header = " ".join(line for line in lines if line.startswith("#"))
    assert "reordered" in header and "final output line" in header
    kas = next(i for i, line in enumerate(lines) if "kas auth:" in line)
    assert lines[kas + 1] == "..." and "dashboard:" in lines[kas + 2]
    ready = next(i for i, line in enumerate(lines) if "Kiro Crew is ready!" in line)
    assert lines[ready - 1] == "..." and "gateway:" in lines[ready - 2]
