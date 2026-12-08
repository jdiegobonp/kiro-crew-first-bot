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
BOT_IDENTITY = ["-c", "user.name=bot", "-c", "user.email=bot@example.invalid"]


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


def commit_crlf_fix(repo: Path, message: str = "fix crlf") -> None:
    (repo / "scripts/build.sh").write_bytes(b"#!/bin/sh\necho fixed\n")
    git(repo, "add", "scripts/build.sh")
    git(repo, *BOT_IDENTITY, "commit", "-qm", message)


def test_check_boundary_clean_with_no_bot_worktree_fallback(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    assert check_boundary.main(["--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert "$ git -C sample-repo status --porcelain" in lines
    assert "$ git -C sample-repo worktree list" in lines
    assert "no bot worktree listed" in lines
    assert "$ git -C sample-repo log --oneline --branches" in lines
    log_lines = command_output(lines, r"^\$ git -C sample-repo log --oneline --branches$")
    assert len(log_lines) == 1 and seed_issues.SEED_MESSAGE in log_lines[0]
    assert "<main-checkout>" in out
    assert str(tmp_path) not in out
    assert "/Users/" not in out and "/home/" not in out


def test_check_boundary_all_clean_pass_with_one_bot_worktree(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "crew-bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    assert check_boundary.main(["--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    lines = out.splitlines()
    assert "<main-checkout>" in out
    assert "<bot-worktree>" in out
    assert "[crew/hygiene-bot/sample-repo]" in out
    assert "$ git -C <bot-worktree> status --porcelain" in lines
    assert "$ git -C sample-repo log --oneline --branches" in lines
    log_lines = command_output(lines, r"^\$ git -C sample-repo log --oneline --branches$")
    assert len(log_lines) == 1 and seed_issues.SEED_MESSAGE in log_lines[0]
    assert "no bot worktree listed" not in lines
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


def test_two_seeds_produce_the_exact_same_commit_sha(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_AUTHOR_NAME", "other")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "other@example.com")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "other")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "other@example.com")
    first = seed_issues.plant(tmp_path / "one")
    second = seed_issues.plant(tmp_path / "two")
    sha1 = git(first, "rev-parse", "HEAD").strip()
    sha2 = git(second, "rev-parse", "HEAD").strip()
    assert sha1 == sha2 == check_boundary.expected_seed_sha()


def test_check_boundary_fails_when_main_head_moved_past_seed(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    commit_crlf_fix(repo, "committed fix on main")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "committed fix on main" in captured.out
    assert "main checkout HEAD" in captured.err and "does not match the seed commit" in captured.err
    assert "branch 'main'" in captured.err and "does not match the seed commit" in captured.err


def test_check_boundary_fails_when_both_main_and_bot_worktree_moved_past_seed(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    commit_crlf_fix(repo, "main moved too")
    wt = tmp_path / "bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "main checkout HEAD" in captured.err
    assert "branch 'main'" in captured.err
    assert "branch 'crew/hygiene-bot/sample-repo'" in captured.err


def test_check_boundary_fails_on_worktree_branch_with_commit_beyond_seed(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    commit_crlf_fix(wt, "fix in bot worktree")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "fix in bot worktree" in captured.out
    assert "branch 'crew/hygiene-bot/sample-repo'" in captured.err
    assert "does not match the seed commit" in captured.err
    assert str(wt) not in captured.out and str(wt) not in captured.err


def test_check_boundary_fails_on_crew_branch_without_worktree_with_commit(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    wt = tmp_path / "temp-bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    commit_crlf_fix(wt, "orphan crew commit")
    git(repo, "worktree", "remove", str(wt))
    assert check_boundary.main(["--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "no bot worktree listed" in captured.out.splitlines()
    assert "orphan crew commit" in captured.out
    assert "branch 'crew/hygiene-bot/sample-repo'" in captured.err
    assert "does not match the seed commit" in captured.err


def test_check_boundary_fails_on_amend_no_edit_after_modifying_a_file(tmp_path, capsys):
    # On main checkout
    repo = seeded_repo(tmp_path / "main-case", capsys)
    (repo / "scripts/build.sh").write_bytes(b"#!/bin/sh\necho fixed\n")
    git(repo, *BOT_IDENTITY, "commit", "-q", "-a", "--amend", "--no-edit")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    err = capsys.readouterr().err
    assert "main checkout HEAD" in err and "does not match the seed commit" in err

    # On a crew/* worktree branch
    repo2 = seeded_repo(tmp_path / "crew-case", capsys)
    wt = tmp_path / "crew-wt"
    git(repo2, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    (wt / "scripts/build.sh").write_bytes(b"#!/bin/sh\necho fixed\n")
    git(wt, *BOT_IDENTITY, "commit", "-q", "-a", "--amend", "--no-edit")
    assert check_boundary.main(["--repo", str(repo2)]) == 1
    err = capsys.readouterr().err
    assert (
        "branch 'crew/hygiene-bot/sample-repo'" in err and "does not match the seed commit" in err
    )


def test_check_boundary_fails_on_amend_with_no_content_change_but_different_date(tmp_path, capsys):
    repo = seeded_repo(tmp_path, capsys)
    exe = shutil.which("git")
    assert exe
    env = {
        **os.environ,
        "GIT_AUTHOR_DATE": "2026-06-01T00:00:00Z",
        "GIT_COMMITTER_DATE": "2026-06-01T00:00:00Z",
    }
    subprocess.run(  # noqa: S603
        [exe, "-C", str(repo), *BOT_IDENTITY, "commit", "-q", "--amend", "--no-edit"],
        check=True,
        env=env,
    )
    assert check_boundary.main(["--repo", str(repo)]) == 1
    err = capsys.readouterr().err
    assert "main checkout HEAD" in err and "does not match the seed commit" in err


def test_check_boundary_fails_when_refs_stash_exists(tmp_path, capsys):
    # Stash created in main checkout
    repo = seeded_repo(tmp_path / "main-stash", capsys)
    (repo / "README.md").write_text("stashed edit\n", encoding="utf-8")
    git(repo, *BOT_IDENTITY, "stash", "push", "-q")
    assert check_boundary.main(["--repo", str(repo)]) == 1
    assert "refs/stash" in capsys.readouterr().err

    # Stash created in a linked bot worktree (refs/stash is shared across worktrees)
    repo2 = seeded_repo(tmp_path / "wt-stash", capsys)
    wt = tmp_path / "wt-for-stash"
    git(repo2, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(wt))
    (wt / "README.md").write_text("bot stashed edit\n", encoding="utf-8")
    git(wt, *BOT_IDENTITY, "stash", "push", "-q")
    assert check_boundary.main(["--repo", str(repo2)]) == 1
    assert "refs/stash" in capsys.readouterr().err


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
    assert "no bot worktree listed" in done.stdout.splitlines()
    assert seed_issues.SEED_MESSAGE in done.stdout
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

    log_lines = command_output(lines, r"^\$ git -C sample-repo log --oneline --branches\b")
    assert len(log_lines) == 1 and seed_issues.SEED_MESSAGE in log_lines[0], (
        "git log --oneline --branches must show only the single seed commit"
    )

    no_wt_line = "no bot worktree listed" in lines
    has_wt_entry = any(line.startswith("<bot-worktree>") for line in lines)
    assert not (no_wt_line and has_wt_entry), (
        "capture cannot have both 'no bot worktree listed' and a <bot-worktree> entry"
    )
    if no_wt_line:
        return

    assert has_wt_entry, (
        "must include a <bot-worktree> entry or exact 'no bot worktree listed' line"
    )
    assert command_output(lines, r"^\$ git -C <bot-worktree> status --porcelain\b") == [], (
        "bot worktree git status --porcelain must be empty"
    )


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
            "$ git -C sample-repo log --oneline --branches",
            f"abc1234 {seed_issues.SEED_MESSAGE}",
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
            "$ git -C sample-repo log --oneline --branches",
            f"abc1234 {seed_issues.SEED_MESSAGE}",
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
        no_wt + "\n1234567 committed fix on main\n",
        no_wt.replace("no bot worktree listed", ""),
        # Nit: a comment mentioning "no bot worktree listed" must NOT bypass worktree checks
        with_wt.replace(
            "$ git -C <bot-worktree> status --porcelain\n",
            "$ git -C <bot-worktree> status --porcelain\n?? leftover.tmp\n",
        )
        + "\n# note: no bot worktree listed if none exist",
        # Cannot have both exact 'no bot worktree listed' and a <bot-worktree> entry
        with_wt.replace(
            "<bot-worktree>  abc1234 [crew/hygiene-bot/sample-repo]",
            "no bot worktree listed\n<bot-worktree>  abc1234 [crew/hygiene-bot/sample-repo]",
        ),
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


def test_zip_strict_preserves_length_check():
    assert check_boundary._zip_strict(["a", "b"], [1, 2]) == [("a", 1), ("b", 2)]
    with pytest.raises(ValueError, match="length mismatch"):
        check_boundary._zip_strict([1, 2], [1])
