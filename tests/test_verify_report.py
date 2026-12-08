import json
from pathlib import Path

import hygiene_checks
import pytest
import seed_issues
import verify_report
from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent
LOCATIONS = {
    "HYG-001": ("config/settings.env", 3),
    "HYG-002": ("requirements.txt", 2),
    "HYG-003": ("README.md", 6),
    "HYG-004": ("src/app.py", 7),
    "HYG-005": ("data/export.csv", 1),
    "HYG-006": ("scripts/build.sh", 1),
}
EXPECTED = list(LOCATIONS)
FULL_REPORT = "\n".join(f"{i}  {f}:{n}" for i, (f, n) in LOCATIONS.items()) + "\n6 findings"


@pytest.fixture
def key(tmp_path):
    path = tmp_path / "expected-issues.json"
    path.write_text(
        json.dumps([{"id": i, "file": f, "line": n} for i, (f, n) in LOCATIONS.items()])
    )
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
    extra = FULL_REPORT + "\nHYG-007  data/export.csv:1\nHYG-099  somewhere.txt:3\n"
    assert run(tmp_path, key, extra) == 0
    assert capsys.readouterr().out == "6/6 issues reported\n"


def test_extra_findings_do_not_hide_a_missing_expected_id(tmp_path, key, capsys):
    report = FULL_REPORT.replace("HYG-004  src/app.py:7\n", "") + "\nHYG-007  data/export.csv:9\n"
    assert run(tmp_path, key, report) == 1
    assert "missing: HYG-004" in capsys.readouterr().out


def test_an_id_at_the_wrong_file_or_line_fails_and_says_where_it_belongs(tmp_path, key, capsys):
    wrong_file = FULL_REPORT.replace("HYG-004  src/app.py:7", "HYG-004  README.md:1")
    assert run(tmp_path, key, wrong_file) == 1
    out = capsys.readouterr().out
    assert out == "5/6 issues reported\nwrong location: HYG-004 (expected src/app.py:7)\n"
    wrong_line = FULL_REPORT.replace("config/settings.env:3", "config/settings.env:4")
    assert run(tmp_path, key, wrong_line) == 1
    assert "wrong location: HYG-001 (expected config/settings.env:3)" in capsys.readouterr().out


def test_the_right_location_anywhere_in_the_report_counts_even_after_a_wrong_one(tmp_path, key):
    assert run(tmp_path, key, "HYG-004  README.md:1\n" + FULL_REPORT) == 0


def test_an_id_only_mentioned_in_prose_does_not_count(tmp_path, key, capsys):
    report = FULL_REPORT.replace("HYG-002  requirements.txt:2", "I did not look for HYG-002 today")
    assert run(tmp_path, key, report) == 1
    assert "missing: HYG-002" in capsys.readouterr().out


def test_markdown_bullets_and_backticks_still_count(tmp_path, key):
    findings = FULL_REPORT.splitlines()[:-1]
    assert run(tmp_path, key, "\n".join(f"- {line}" for line in findings)) == 0
    assert run(tmp_path, key, "\n".join(f"* `{line}`" for line in findings)) == 0
    assert run(tmp_path, key, "\n".join(f"> {line}" for line in findings)) == 0


def test_the_make_target_quotes_the_report_path():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert '--report "$(REPORT)"' in makefile


def test_missing_report_or_key_is_exit_2(tmp_path, key, capsys):
    assert verify_report.main(["--report", str(tmp_path / "nope.md"), "--expected", str(key)]) == 2
    assert "cannot read the report" in capsys.readouterr().err
    report = tmp_path / "r.md"
    report.write_text(FULL_REPORT)
    absent = tmp_path / "absent.json"
    assert verify_report.main(["--report", str(report), "--expected", str(absent)]) == 2
    assert "make seed" in capsys.readouterr().err


def test_an_empty_answer_key_never_passes(tmp_path):
    empty = tmp_path / "expected-issues.json"
    empty.write_text("[]")
    assert run(tmp_path, empty, FULL_REPORT) == 2


def seeded(tmp_path, capsys):
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    return tmp_path / "sample-repo", tmp_path / "expected-issues.json"


def test_grader_self_test_reference_checker_report_verifies_against_a_real_seed(tmp_path, capsys):
    """Shows the grader works. It is not evidence about the bot."""
    repo, key_path = seeded(tmp_path, capsys)
    lines = [f"{i}  {f}:{n}" for i, f, n in hygiene_checks.find_issues(repo)]
    assert run(tmp_path, key_path, "\n".join(lines) + "\n") == 0


def test_the_seeded_key_locations_match_what_the_tests_assume(tmp_path, capsys):
    _repo, key_path = seeded(tmp_path, capsys)
    key = {i["id"]: (i["file"], i["line"]) for i in json.loads(key_path.read_text())}
    assert key == LOCATIONS


BOT_RUN = ROOT / "docs/transcripts/bot-read-run.txt"
TRANSCRIPT = ROOT / "docs/transcripts/verify-report.txt"


def report_lines(text):
    return [line for line in text.splitlines() if line.startswith("HYG-")]


def test_the_bot_read_capture_is_complete_and_both_m6_rows_are_cleared():
    import check_captures

    text = BOT_RUN.read_text(encoding="utf-8")
    assert "NEEDS HUMAN CAPTURE" not in text
    assert "NEEDS HUMAN CAPTURE" not in TRANSCRIPT.read_text(encoding="utf-8")
    listed = {
        rel for milestone, rel, _g in check_captures.missing(ROOT) if milestone == "m6-verify"
    }
    assert listed == set()


def test_the_bot_read_capture_is_the_verbatim_report_plus_the_redacted_location_block(
    tmp_path, capsys
):
    text = BOT_RUN.read_text(encoding="utf-8")
    assert report_lines(text) == [f"{i}  {f}:{n}" for i, (f, n) in LOCATIONS.items()]
    assert text.rstrip().endswith("6 findings")
    assert "Repo location: ~/Documents/jdiegobonp/kiro-crew-first-bot/sample-repo" in text
    assert "Git history: one commit" in text
    assert "/Users/<user>/... to ~" in text
    # no real home path, account name or token
    assert "/Users/" not in text.replace("/Users/<user>/", "")
    assert "/home/" not in text and "token" not in text.lower()
    assert "reports/bot-run" not in text


def test_the_bot_read_capture_scores_six_of_six_against_a_fresh_seed(tmp_path, capsys):
    _repo, key_path = seeded(tmp_path, capsys)
    args = ["--report", str(BOT_RUN), "--expected", str(key_path)]
    assert verify_report.main(args) == 0
    assert capsys.readouterr().out == "6/6 issues reported\n"


def test_the_verify_transcript_matches_what_the_command_prints_on_the_capture(tmp_path, capsys):
    """Re-runs both commands from the transcript and compares their output line for line."""
    _repo, key_path = seeded(tmp_path, capsys)
    text = TRANSCRIPT.read_text(encoding="utf-8")
    body = "\n".join(region_lines(text, "verify-report-pass-fail"))
    assert "NEEDS HUMAN CAPTURE" not in body
    assert "$ make verify-report REPORT=docs/transcripts/bot-read-run.txt" in body
    assert "$ grep -v '^HYG-004' docs/transcripts/bot-read-run.txt" in body
    assert "$ make verify-report REPORT=/tmp/one-missing.md" in body
    one_missing = tmp_path / "one-missing.md"
    one_missing.write_text(
        "".join(
            line
            for line in BOT_RUN.read_text(encoding="utf-8").splitlines(keepends=True)
            if not line.startswith("HYG-004")
        ),
        encoding="utf-8",
    )
    for report, code in ((BOT_RUN, 0), (one_missing, 1)):
        args = ["--report", str(report), "--expected", str(key_path)]
        assert verify_report.main(args) == code
        printed = capsys.readouterr().out
        assert printed in body + "\n", printed
    assert "exit 0" in body and "exit 2" in body


def test_a_capture_whose_only_marker_is_one_section_still_counts_as_incomplete(tmp_path):
    import check_captures

    target = tmp_path / check_captures.BOT_READ_RUN
    target.parent.mkdir(parents=True)
    done = BOT_RUN.read_text(encoding="utf-8")
    target.write_text(done, encoding="utf-8")
    assert check_captures.BOT_READ_RUN not in {r for _m, r, _g in check_captures.missing(tmp_path)}
    target.write_text(
        done.replace("Repo location:", "NEEDS HUMAN CAPTURE (location)\nRepo location:"),
        encoding="utf-8",
    )
    assert check_captures.BOT_READ_RUN in {r for _m, r, _g in check_captures.missing(tmp_path)}


def test_a_leading_sample_repo_prefix_on_the_reported_path_is_ignored(tmp_path, key, capsys):
    prefixed = FULL_REPORT.replace("HYG-004  src/app.py:7", "HYG-004  sample-repo/src/app.py:7")
    assert run(tmp_path, key, prefixed) == 0
    dotted = FULL_REPORT.replace(
        "HYG-001  config/settings.env:3", "HYG-001  ./config/settings.env:3"
    )
    assert run(tmp_path, key, dotted) == 0
    both = "\n".join(f"- `sample-repo/{line}`" for line in FULL_REPORT.splitlines()[:-1]).replace(
        "sample-repo/HYG", "HYG"
    )
    assert run(tmp_path, key, both) == 0
    capsys.readouterr()


def test_only_a_leading_sample_repo_prefix_is_stripped(tmp_path, key, capsys):
    other = FULL_REPORT.replace("HYG-004  src/app.py:7", "HYG-004  other/sample-repo/src/app.py:7")
    assert run(tmp_path, key, other) == 1
    wrong = FULL_REPORT.replace("HYG-004  src/app.py:7", "HYG-004  sample-repo/README.md:7")
    assert run(tmp_path, key, wrong) == 1
    assert "wrong location: HYG-004" in capsys.readouterr().out


def test_check_captures_lists_the_verify_transcript_while_it_is_a_placeholder(tmp_path):
    import check_captures

    transcript = "docs/transcripts/verify-report.txt"
    listed = {rel for _m, rel, _g in check_captures.missing(ROOT)}
    if "NEEDS HUMAN CAPTURE" in TRANSCRIPT.read_text(encoding="utf-8"):
        assert transcript in listed
    (tmp_path / "docs/transcripts").mkdir(parents=True)
    (tmp_path / transcript).write_text("NEEDS HUMAN CAPTURE\n")
    assert transcript in {rel for _m, rel, _g in check_captures.missing(tmp_path)}
    (tmp_path / transcript).write_text("$ make verify-report\n6/6 issues reported\n")
    assert transcript not in {rel for _m, rel, _g in check_captures.missing(tmp_path)}


def make_version_line():
    import subprocess

    out = subprocess.run(  # noqa: S603, S607
        ["bash", "-c", "make --version | head -1"], capture_output=True, text=True, check=False
    )
    return out.stdout.strip()


def make_major(line):
    import re

    found = re.search(r"(\d+)\.\d+", line)
    return int(found.group(1)) if found else None


def test_the_transcript_is_in_real_order_records_the_make_version_and_is_unedited():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    body = "\n".join(region_lines(text, "verify-report-pass-fail"))
    assert body.splitlines()[:2] == ["$ make --version | head -1", body.splitlines()[1]]
    assert body.splitlines()[1].startswith("GNU Make ")
    error = "make: *** [Makefile:"
    assert body.index("missing: HYG-004") < body.index(error) < body.index("exit 2")
    assert "only edit" not in text and "[verify-report]" not in text


def test_regenerating_the_transcript_with_the_script_reproduces_the_committed_file(
    tmp_path, capsys
):
    """Byte for byte, so a Makefile edit that shifts the error line fails until it is re-run.

    The make error format depends on the make major version (3.81 prints no line number), so a
    different major version skips locally. In CI it must run: there it fails instead of skipping.
    """
    import os
    import shutil

    import capture_verify_report

    committed = TRANSCRIPT.read_text(encoding="utf-8")
    recorded = next(ln for ln in committed.splitlines() if ln.startswith("GNU Make "))
    local = make_version_line()
    if make_major(local) != make_major(recorded):
        reason = f"transcript recorded {recorded!r}; local make is {local!r} (different major)"
        if os.environ.get("CI"):
            pytest.fail(reason + ": CI must run this comparison")
        pytest.skip(reason)

    root = tmp_path / "proj"
    (root / "scripts").mkdir(parents=True)
    (root / "docs/transcripts").mkdir(parents=True)
    shutil.copy(ROOT / "Makefile", root / "Makefile")
    for name in ["verify_report.py", "seed_issues.py"]:
        shutil.copy(ROOT / "scripts" / name, root / "scripts" / name)
    shutil.copy(BOT_RUN, root / "docs/transcripts/bot-read-run.txt")
    seed_issues.main(["--root", str(root)])
    capsys.readouterr()
    out = tmp_path / "regenerated.txt"
    assert capture_verify_report.main(["--root", str(root), "--out", str(out)]) == 0
    regenerated = out.read_text(encoding="utf-8")
    # Only the minor/patch part of the recorded version may differ (4.3 vs 4.4.1).
    assert regenerated.replace(local, recorded, 1) == committed
