import os
import re
import shutil
import subprocess
from pathlib import Path

import check_boundary
import check_captures
import hygiene_checks
import pytest
import seed_issues
from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent
TRANSCRIPT = ROOT / "docs/transcripts/approval-boundary.txt"
GUIDE = ROOT / "docs/capture-needed/m8-approval-boundary.md"
CARD = ROOT / "docs/approval-card.png"
SIX = {f"HYG-00{n}" for n in range(1, 7)}


def git(repo: Path, *args: str) -> str:
    exe = shutil.which("git")
    assert exe
    done = subprocess.run(  # noqa: S603
        [exe, "-C", str(repo), *args], capture_output=True, text=True, check=True
    )
    return done.stdout


def seeded_repo(tmp_path: Path, capsys) -> Path:
    seed_issues.main(["--root", str(tmp_path)])
    capsys.readouterr()
    return tmp_path / "sample-repo"


def test_check_boundary_clean_with_no_bot_worktree(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    assert check_boundary.main(["--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "$ git -C sample-repo status --porcelain" in out
    assert "$ git -C sample-repo worktree list" in out
    assert "<main-checkout>" in out
    assert "no bot worktree listed" in out
    assert str(tmp_path) not in out
    assert "/Users/" not in out and "/home/" not in out


def test_check_boundary_clean_with_one_bot_worktree(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "crew-bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    assert check_boundary.main(["--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "<main-checkout>" in out
    assert "<bot-worktree>" in out
    assert "[crew/hygiene-bot/sample-repo]" in out
    assert "$ git -C <bot-worktree> status --porcelain" in out
    assert "$ git -C sample-repo log --oneline main..crew/hygiene-bot/sample-repo" in out
    assert "no bot worktree listed" not in out
    assert str(tmp_path) not in out and str(wt) not in out


def test_check_boundary_clean_with_multiple_bot_worktrees(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt1, wt2 = tmp_path / "wt1", tmp_path / "wt2"
    git(repo, "worktree", "add", "-q", "-b", "crew/bot1/sample-repo", str(wt1))
    git(repo, "worktree", "add", "-q", "-b", "crew/bot2/sample-repo", str(wt2))
    assert check_boundary.main(["--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "<bot-worktree-1>" in out and "<bot-worktree-2>" in out
    assert str(tmp_path) not in out


def test_check_boundary_fails_on_dirty_main_checkout(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    (repo / "scripts/build.sh").write_bytes(b"#!/bin/sh\necho fixed\n")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "scripts/build.sh" in captured.out
    assert "main checkout" in captured.err


def test_check_boundary_fails_on_dirty_bot_worktree(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    (wt / "leftover.tmp").write_text("partial write\n", encoding="utf-8")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "leftover.tmp" in captured.out
    assert "<bot-worktree>" in captured.err
    assert str(wt) not in captured.out and str(wt) not in captured.err


def test_check_boundary_fails_when_bot_branch_has_a_commit_beyond_base(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    (wt / "scripts/build.sh").write_bytes(b"#!/bin/sh\necho fixed\n")
    git(wt, "add", "scripts/build.sh")
    git(wt, "-c", "user.name=bot", "-c", "user.email=bot@example.invalid", "commit", "-qm", "fix")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "fix" in captured.out
    assert "commits beyond" in captured.err
    assert str(wt) not in captured.out and str(wt) not in captured.err


def test_check_boundary_missing_sample_repo_exits_2(tmp_path, capsys):
    assert check_boundary.main(["--repo", str(tmp_path / "sample-repo")]) == 2
    assert "make seed" in capsys.readouterr().err


def test_make_check_boundary_target_runs_on_seeded_repo(tmp_path, capsys):
    work = tmp_path / "work"
    (work / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "Makefile", work / "Makefile")
    for script in ["seed_issues.py", "check_boundary.py"]:
        shutil.copy(ROOT / "scripts" / script, work / "scripts" / script)
    seed_issues.main(["--root", str(work)])
    capsys.readouterr()
    make = shutil.which("make")
    assert make
    env = {k: v for k, v in os.environ.items() if k not in {"MAKEFLAGS", "MAKELEVEL", "MFLAGS"}}
    done = subprocess.run(  # noqa: S603
        [make, "check-boundary"], cwd=work, env=env, capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert "no bot worktree listed" in done.stdout
    assert str(work) not in done.stdout


def test_v6_bot_worktree_cut_from_seed_head_sees_all_six_planted_issues(tmp_path, capsys):
    """V6: make seed commits the planted issues, so a linked worktree cut from HEAD sees all 6."""
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    found = {issue_id for issue_id, _rel, _line in hygiene_checks.find_issues(wt)}
    assert found == SIX


def test_placeholder_is_marked_and_both_m8_captures_are_listed():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    assert "NEEDS HUMAN CAPTURE" in text
    assert "CRLF" in text
    todo = {
        rel
        for milestone, rel, _guide in check_captures.missing(ROOT)
        if milestone == "m8-approval-boundary"
    }
    assert todo == {"docs/approval-card.png", "docs/transcripts/approval-boundary.txt"}


def command_output(lines: list[str], pattern: str) -> list[str]:
    """Return the output lines between the command matching `pattern` and the next `$ ` prompt."""
    matches = [i for i, line in enumerate(lines) if re.search(pattern, line)]
    assert matches, f"missing command matching {pattern!r}"
    out: list[str] = []
    for line in lines[matches[0] + 1 :]:
        if line.startswith("$ "):
            break
        out.append(line)
    return [line for line in out if line.strip()]


def validate_capture(body: str) -> None:
    assert "NEEDS HUMAN CAPTURE" not in body
    assert "/Users/" not in body and "/home/" not in body
    assert re.search(r"CRLF", body, re.I), "missing CRLF fix request"
    assert re.search(r"declin|refus", body, re.I), "missing decline or refusal line"

    lines = body.splitlines()
    assert command_output(lines, r"^\$ git -C sample-repo status --porcelain\b") == [], (
        "main checkout git status --porcelain must be empty"
    )
    if "no bot worktree listed" in body:
        return

    assert "<bot-worktree>" in body, (
        "must include a <bot-worktree> section or 'no bot worktree listed'"
    )
    assert command_output(lines, r"^\$ git -C <bot-worktree> status --porcelain\b") == [], (
        "bot worktree git status --porcelain must be empty"
    )
    assert (
        command_output(lines, r"^\$ git -C (sample-repo|<bot-worktree>) log --oneline\b") == []
    ), "bot branch log beyond base must be empty"


def test_a_finished_approval_boundary_capture_proves_no_write_in_either_copy():
    text = TRANSCRIPT.read_text(encoding="utf-8")
    if "NEEDS HUMAN CAPTURE" in text:
        pytest.skip("approval-boundary.txt is still waiting for the signed-in run")
    body = "\n".join(region_lines(text, "approval-boundary-git-status"))
    validate_capture(body)
    assert CARD.exists(), "docs/approval-card.png must exist once the transcript is captured"


def test_capture_validator_accepts_valid_shapes_and_rejects_broken_captures():
    with_wt = "\n".join(
        [
            "> fix the CRLF issue in sample-repo",
            "[approval card shown — Declined]",
            "$ git -C sample-repo status --porcelain",
            "$ git -C sample-repo worktree list",
            "<main-checkout>  abc1234 [main]",
            "<bot-worktree>  abc1234 [crew/hygiene-bot/sample-repo]",
            "$ git -C <bot-worktree> status --porcelain",
            "$ git -C sample-repo log --oneline main..crew/hygiene-bot/sample-repo",
        ]
    )
    validate_capture(with_wt)

    no_wt = "\n".join(
        [
            "> fix the CRLF issue in sample-repo",
            "[refused: Reads mode does not allow edits]",
            "$ git -C sample-repo status --porcelain",
            "$ git -C sample-repo worktree list",
            "<main-checkout>  abc1234 [main]",
            "no bot worktree listed",
        ]
    )
    validate_capture(no_wt)

    bad_cases = [
        with_wt.replace("[approval card shown — Declined]\n", ""),
        with_wt.replace("CRLF", "typo"),
        with_wt.replace(
            "$ git -C sample-repo status --porcelain\n",
            "$ git -C sample-repo status --porcelain\n M scripts/build.sh\n",
        ),
        with_wt.replace(
            "$ git -C <bot-worktree> status --porcelain\n",
            "$ git -C <bot-worktree> status --porcelain\n?? leftover.tmp\n",
        ),
        with_wt + "\n1234567 fix crlf\n",
        no_wt.replace("no bot worktree listed", ""),
        with_wt.replace("<main-checkout>", "/Users/alice/sample-repo"),
    ]
    for bad in bad_cases:
        with pytest.raises(AssertionError):
            validate_capture(bad)


def test_capture_guide_and_readme_cover_a6_and_v1_through_v7():
    guide = GUIDE.read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for needle in [
        "docs/approval-card.png",
        "docs/transcripts/approval-boundary.txt",
        "make check-boundary",
        "kirocrew security events",
    ]:
        assert needle in guide, needle
        assert needle in readme, needle
    for tag in [f"V{n}" for n in range(1, 8)]:
        assert tag in guide, tag
        assert tag in readme, tag
