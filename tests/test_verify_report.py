import json
from pathlib import Path

import hygiene_checks
import pytest
import seed_issues
import verify_report

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = [f"HYG-00{n}" for n in range(1, 7)]
FULL_REPORT = "\n".join(
    [
        "HYG-001  config/settings.env:3",
        "HYG-002  requirements.txt:2",
        "HYG-003  README.md:6",
        "HYG-004  src/app.py:7",
        "HYG-005  data/export.csv:1",
        "HYG-006  scripts/build.sh:1",
        "6 findings",
    ]
)


@pytest.fixture
def key(tmp_path):
    path = tmp_path / "expected-issues.json"
    path.write_text(json.dumps([{"id": i, "file": "f", "line": 1} for i in EXPECTED]))
    return path


def run(tmp_path, key, report_text):
    report = tmp_path / "latest.md"
    report.write_text(report_text, encoding="utf-8")
    return verify_report.main(["--report", str(report), "--expected", str(key)])


def test_all_six_present_passes(tmp_path, key, capsys):
    assert run(tmp_path, key, FULL_REPORT) == 0
    assert capsys.readouterr().out == "6/6 issues reported\n"


@pytest.mark.parametrize("gone", EXPECTED)
def test_removing_any_one_id_fails_and_names_it(tmp_path, key, capsys, gone):
    report = "\n".join(line for line in FULL_REPORT.splitlines() if not line.startswith(gone))
    assert run(tmp_path, key, report) == 1
    assert capsys.readouterr().out == f"5/6 issues reported\nmissing: {gone}\n"


def test_extra_findings_are_ignored(tmp_path, key, capsys):
    extra = FULL_REPORT + "\nHYG-007  data/export.csv:110001\nHYG-099  somewhere.txt:3\n"
    assert run(tmp_path, key, extra) == 0
    assert capsys.readouterr().out == "6/6 issues reported\n"


def test_extra_findings_do_not_hide_a_missing_expected_id(tmp_path, key, capsys):
    report = FULL_REPORT.replace("HYG-004  src/app.py:7\n", "") + "\nHYG-007  data/export.csv:9\n"
    assert run(tmp_path, key, report) == 1
    assert "missing: HYG-004" in capsys.readouterr().out


def test_an_id_only_mentioned_in_prose_does_not_count(tmp_path, key, capsys):
    report = FULL_REPORT.replace("HYG-002  requirements.txt:2", "I did not look for HYG-002 today")
    assert run(tmp_path, key, report) == 1
    assert "missing: HYG-002" in capsys.readouterr().out


def test_markdown_bullets_and_backticks_still_count(tmp_path, key):
    findings = FULL_REPORT.splitlines()[:-1]
    assert run(tmp_path, key, "\n".join(f"- {line}" for line in findings)) == 0
    assert run(tmp_path, key, "\n".join(f"* `{line}`" for line in findings)) == 0
    assert run(tmp_path, key, "\n".join(f"> {line}" for line in findings)) == 0


def test_missing_report_or_key_is_exit_2(tmp_path, key, capsys):
    assert verify_report.main(["--report", str(tmp_path / "nope.md"), "--expected", str(key)]) == 2
    assert "cannot read the report" in capsys.readouterr().err
    report = tmp_path / "r.md"
    report.write_text(FULL_REPORT)
    absent = tmp_path / "absent.json"
    assert verify_report.main(["--report", str(report), "--expected", str(absent)]) == 2
    assert "make seed" in capsys.readouterr().err


def test_an_empty_answer_key_never_passes(tmp_path, capsys):
    empty = tmp_path / "expected-issues.json"
    empty.write_text("[]")
    assert run(tmp_path, empty, FULL_REPORT) == 2


def test_the_reference_checker_report_verifies_against_a_real_seed(tmp_path, capsys):
    assert seed_issues.main(["--root", str(tmp_path)]) == 0
    capsys.readouterr()
    lines = [f"{i}  {f}:{n}" for i, f, n in hygiene_checks.find_issues(tmp_path / "sample-repo")]
    report = tmp_path / "latest.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    args = ["--report", str(report), "--expected", str(tmp_path / "expected-issues.json")]
    assert verify_report.main(args) == 0


def test_verify_report_transcript_matches_real_runs(tmp_path, capsys):
    from test_snippet_contract import region_lines

    body = region_lines(
        (ROOT / "docs/transcripts/verify-report.txt").read_text(encoding="utf-8"),
        "verify-report-pass-fail",
    )
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    found = hygiene_checks.find_issues(tmp_path / "sample-repo")
    report = tmp_path / "latest.md"
    report.write_text("".join(f"{i}  {f}:{n}\n" for i, f, n in found), encoding="utf-8")
    key = tmp_path / "expected-issues.json"

    assert verify_report.main(["--report", str(report), "--expected", str(key)]) == 0
    passing = capsys.readouterr().out.splitlines()
    report.write_text(report.read_text().replace("HYG-004  src/app.py:7\n", ""), encoding="utf-8")
    assert verify_report.main(["--report", str(report), "--expected", str(key)]) == 1
    failing = capsys.readouterr().out.splitlines()

    outputs = [line for line in body if not line.startswith(("#", "$", "make:"))]
    assert outputs == passing + failing
    assert "make: *** [...] Error 1" in body
