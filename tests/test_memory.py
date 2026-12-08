import re
from pathlib import Path

import check_captures
import hygiene_checks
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
    assert "HYG-007  data/export.csv:1" in lines


def test_file_over_1mb_still_gets_every_other_check(tmp_path):
    big = tmp_path / "huge.txt"
    payload = b"AKIA1234567890ABCDEF\r\nTODO fix me\r\n" + (b"x" * (hygiene_checks.MAX_BYTES + 16))
    big.write_bytes(payload)
    ids = {issue_id for issue_id, _rel, _line in hygiene_checks.find_issues(tmp_path)}
    assert {"HYG-001", "HYG-004", "HYG-005", "HYG-006"} <= ids
    assert hygiene_checks.find_missing_trailing_newline(tmp_path) == [("HYG-007", "huge.txt", 1)]


def test_failing_check_surfaces_as_error_never_no_findings(tmp_path, monkeypatch, capsys):
    (tmp_path / "sample.txt").write_bytes(b"ok\n")

    def boom(self):
        raise PermissionError("permission denied")

    monkeypatch.setattr(Path, "read_bytes", boom)
    rc = hygiene_checks.main([str(tmp_path)])
    captured = capsys.readouterr()
    assert rc == 2
    assert captured.out == ""
    assert "check error:" in captured.err and "permission denied" in captured.err
    assert "no findings" not in (captured.out + captured.err).lower()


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


def test_m7_memory_capture_clears_check_captures_and_has_real_transcript():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    assert "NEEDS HUMAN CAPTURE" not in text
    todo = {rel for milestone, rel, _ in check_captures.missing(ROOT) if milestone == "m7-memory"}
    assert todo == set()
    assert "12:59 aborted headless scan" in text and "exit 3" in text and "0.2165" in text

    body = "\n".join(region_lines(text, "memory-correction-report"))
    assert "kirocrew chat --headless --agent hygiene-bot" in body
    assert re.search(r"^Lesson saved:.*HYG-007.*trailing newline", body, re.M | re.I)
    prompt = (
        "> Run the hygiene check now. Load and follow skills/repo-hygiene/SKILL.md and apply any"
        " saved lessons. Do a fresh read of sample-repo; ignore previous runs. Read only."
    )
    assert prompt in body
    after_prompt = body.split(prompt, 1)[1]
    ids = {m.group(1) for m in verify_report.FINDING.finditer(after_prompt)}
    assert set(SIX) <= ids, f"missing original findings: {sorted(set(SIX) - ids)}"
    assert "\n6 findings\n" in after_prompt
    assert "HYG-007 fired on nothing" in after_prompt
    assert "data/export.csv" in after_prompt and "0x31" in after_prompt
    assert "data/export.csv:1" in after_prompt
    assert "HYG-005" in after_prompt and "SKILL.md" in after_prompt
    assert "/Users/" not in text and "/home/" not in text


def test_m7_docs_note_that_lessons_screenshot_is_optional():
    guide = " ".join(GUIDE.read_text(encoding="utf-8").split())
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
    assert "Memory > Lessons" in guide and "optional" in guide.lower()
    assert "Memory > Lessons" in readme and "optional" in readme.lower()
