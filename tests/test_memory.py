import re
from pathlib import Path

import check_captures
import hygiene_checks
import pytest
import seed_issues
import verify_report
from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT = ROOT / "docs/transcripts/memory-correction.txt"
GUIDE = ROOT / "docs/capture-needed/m7-memory.md"
SIX = [f"HYG-00{n}" for n in range(1, 7)]


def test_trailing_newline_check_flags_only_files_that_lack_one(tmp_path):
    (tmp_path / "ok.txt").write_bytes(b"a\nb\n")
    (tmp_path / "bad.txt").write_bytes(b"a\nb\nc")
    (tmp_path / "empty.txt").write_bytes(b"")
    (tmp_path / "blob.bin").write_bytes(b"\x00\x01\x02")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_bytes(b"ref: x")
    assert hygiene_checks.find_missing_trailing_newline(tmp_path) == [("HYG-007", "bad.txt", 1)]


def test_on_the_seeded_repo_exactly_one_file_lacks_a_trailing_newline(tmp_path, capsys):
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    repo = tmp_path / "sample-repo"
    assert hygiene_checks.find_missing_trailing_newline(repo) == [("HYG-007", "data/export.csv", 1)]
    assert {i for i, _f, _n in hygiene_checks.find_issues(repo)} == set(SIX)


def test_the_new_check_is_opt_in_so_the_six_seeded_findings_do_not_change(tmp_path, capsys):
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    repo = str(tmp_path / "sample-repo")
    assert hygiene_checks.main([repo]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 6
    assert hygiene_checks.main(["--trailing-newline", repo]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines] == [*SIX, "HYG-007"]


def test_verify_report_still_passes_with_the_extra_memory_check(tmp_path, capsys):
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    hygiene_checks.main(["--trailing-newline", str(tmp_path / "sample-repo")])
    report = tmp_path / "latest.md"
    report.write_text(capsys.readouterr().out, encoding="utf-8")
    args = ["--report", str(report), "--expected", str(tmp_path / "expected-issues.json")]
    assert verify_report.main(args) == 0
    assert capsys.readouterr().out == "6/6 issues reported\n"


def test_capture_guide_reference_report_is_what_the_checker_prints(tmp_path, capsys):
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    hygiene_checks.main(["--trailing-newline", str(tmp_path / "sample-repo")])
    printed = capsys.readouterr().out.strip()
    block = re.search(r"```text\n(.*?)```", GUIDE.read_text(encoding="utf-8"), re.S)
    assert block and block.group(1).strip() == printed


def test_placeholder_is_marked_and_listed_until_a_human_captures_it():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    assert "NEEDS HUMAN CAPTURE" in text
    assert "also flag files without a trailing newline" in text
    todo = {rel for milestone, rel, _ in check_captures.missing(ROOT) if milestone == "m7-memory"}
    assert todo == {"docs/transcripts/memory-correction.txt"}


def test_a_finished_capture_shows_the_correction_memory_entry_six_findings_and_the_new_check():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    if "NEEDS HUMAN CAPTURE" in text:
        pytest.skip("memory-correction.txt is still waiting for the signed-in run")
    body = "\n".join(region_lines(text, "memory-correction-report"))
    assert "also flag files without a trailing newline" in body
    entry = re.search(r"Memory/Notes:(.*?)^next run:", body, re.S | re.M)
    assert entry, "no Memory/Notes entry before the next run"
    assert re.search(r"trailing newline", entry.group(1), re.I), (
        "entry does not record the correction"
    )
    ids = {m.group(1) for m in verify_report.FINDING.finditer(body.split("next run:", 1)[1])}
    assert set(SIX) <= ids, f"missing original findings: {sorted(set(SIX) - ids)}"
    assert ids - set(SIX), "no finding for the new check"
    assert "/Users/" not in body


def test_the_placeholder_asks_for_the_memory_or_notes_entry():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    assert "Memory/Notes:" in text
    assert "approve" in GUIDE.read_text(encoding="utf-8").lower()
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert "approval card appears for the bot's memory or notes, **approve it**" in readme
