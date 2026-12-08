"""Every snippet region this branch is responsible for exists at its path and fits its budget.

(snippet id, file, max_lines, milestone). Only snippets of milestones present on this branch
are listed; each milestone adds its own rows.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

SNIPPETS = [
    ("make-setup-target", "Makefile", 20, "m1-install"),
    ("doctor-status-output", "docs/transcripts/doctor-status.txt", 20, "m1-install"),
    ("seed-issue-catalog", "scripts/seed_issues.py", 25, "m2-sample-repo"),
    ("seed-write-expected", "scripts/seed_issues.py", 20, "m2-sample-repo"),
    ("make-seed-output", "docs/transcripts/make-seed.txt", 15, "m2-sample-repo"),
    ("skill-frontmatter", "skills/repo-hygiene/SKILL.md", 25, "m3-skill"),
    ("skill-report-format", "skills/repo-hygiene/SKILL.md", 15, "m3-skill"),
    ("skill-install-commands", "README.md", 10, "m3-skill"),
    ("bot-goal-settings", "bot/BOT.md", 25, "m4-bot-setup"),
    ("schedule-manual-trigger", "README.md", 12, "m5-schedule"),
    ("verify-report-core", "scripts/verify_report.py", 25, "m6-verify"),
    ("verify-report-pass-fail", "docs/transcripts/verify-report.txt", 15, "m6-verify"),
    ("memory-correction-report", "docs/transcripts/memory-correction.txt", 15, "m7-memory"),
    (
        "approval-boundary-git-status",
        "docs/transcripts/approval-boundary.txt",
        18,
        "m8-approval-boundary",
    ),
    ("log-credits-row", "scripts/log_credits.py", 25, "m9-credits"),
    ("credits-make-targets", "Makefile", 15, "m9-credits"),
    ("zero-token-cron-job", "docs/credits.md", 12, "m9-credits"),
    ("make-clean-target", "Makefile", 15, "m10-cleanup"),
]


def region_lines(text: str, snippet_id: str) -> list[str]:
    lines = text.splitlines()
    start = re.compile(rf"(?<!end)region snippet:{re.escape(snippet_id)}\b")
    end = re.compile(rf"endregion snippet:{re.escape(snippet_id)}\b")
    begin = [i for i, line in enumerate(lines) if start.search(line)]
    stop = [i for i, line in enumerate(lines) if end.search(line)]
    assert len(begin) == 1, f"{snippet_id}: expected exactly one start marker"
    assert len(stop) == 1, f"{snippet_id}: expected exactly one end marker"
    assert begin[0] < stop[0], f"{snippet_id}: end marker before start marker"
    return lines[begin[0] + 1 : stop[0]]


@pytest.mark.parametrize(("snippet_id", "file", "max_lines", "milestone"), SNIPPETS)
def test_snippet_region_exists_and_fits(snippet_id, file, max_lines, milestone):
    body = region_lines((ROOT / file).read_text(encoding="utf-8"), snippet_id)
    assert body, f"{snippet_id} ({milestone}) is empty"
    assert len(body) <= max_lines, f"{snippet_id} has {len(body)} lines, budget {max_lines}"


def test_make_setup_region_uses_agent_only_with_a_comment_and_runs_doctor():
    body = "\n".join(region_lines((ROOT / "Makefile").read_text(), "make-setup-target"))
    assert "kirocrew setup --agent-only" in body
    assert "# --agent-only: non-interactive" in body
    assert "kirocrew doctor" in body
    assert "--approval-mode" not in body


def test_check_gateway_has_no_snippet_region_of_its_own():
    makefile = (ROOT / "Makefile").read_text()
    target = makefile[makefile.index("check-gateway:") :].split("\n\n", 1)[0]
    assert "region snippet" not in target
    assert "localhost:$(PORT)" in target


def test_make_seed_transcript_matches_a_real_run(tmp_path, capsys):
    import seed_issues

    assert seed_issues.main(["--root", str(tmp_path)]) == 0
    real = capsys.readouterr().out.splitlines()
    text = (ROOT / "docs/transcripts/make-seed.txt").read_text(encoding="utf-8")
    body = region_lines(text, "make-seed-output")
    assert body[2 : 2 + len(real)] == real
