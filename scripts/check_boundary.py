#!/usr/bin/env python3
"""Check the m8 approval boundary across the main checkout, bot worktrees, and all local branches.

Runs after the reader declines the bot's edit approval card (amendment A6, acceptance #7):
- `git -C sample-repo status --porcelain` must be empty,
- `git -C sample-repo worktree list` locates any linked bot worktrees; if none are listed,
  prints an explicit `no bot worktree listed` line,
- for every linked worktree: `git -C <bot-worktree> status --porcelain` must be empty,
- re-plants the deterministic seed in a temp dir via `seed_issues.plant` and takes its exact
  commit SHA:
  - main checkout `HEAD` must equal that exact seed SHA (catches commits and `--amend`),
  - every local branch tip in `refs/heads` (including `crew/*` branches with or without a
    worktree) and every detached bot worktree `HEAD` must equal that exact seed SHA,
  - `refs/stash` must not exist (stashes are shared across worktrees),
  - prints `$ git -C sample-repo log --oneline --branches`, which shows only the seed commit when
    clean.

All paths in the output are redacted to placeholders (`<main-checkout>`, `<bot-worktree>`), so
the output never contains usernames or home directories and can be pasted into
`docs/transcripts/approval-boundary.txt`.

Exit 0: clean everywhere. Exit 1: changes, extra/amended commits, or stash found. Exit 2: missing.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess  # noqa: S404  # nosec B404
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import seed_issues

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Worktree:
    path: Path
    head: str
    branch: str | None  # short branch name, or None when detached


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    exe = shutil.which("git")
    if exe is None:
        sys.exit("git is required")
    return subprocess.run(  # noqa: S603  # nosec B603
        [exe, "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def parse_worktrees(porcelain: str) -> list[Worktree]:
    entries: list[Worktree] = []
    path: Path | None = None
    head = ""
    branch: str | None = None
    for raw in [*porcelain.splitlines(), ""]:
        line = raw.strip()
        if not line:
            if path is not None:
                entries.append(Worktree(path=path, head=head, branch=branch))
                path, head, branch = None, "", None
            continue
        if line.startswith("worktree "):
            path = Path(line[9:])
        elif line.startswith("HEAD "):
            head = line[5:]
        elif line.startswith("branch "):
            ref = line[7:]
            branch = ref.removeprefix("refs/heads/")
    return entries


def format_worktree(label: str, wt: Worktree) -> str:
    short_sha = wt.head[:7] if wt.head else "0000000"
    ref = f"[{wt.branch}]" if wt.branch else "(detached HEAD)"
    return f"{label}  {short_sha} {ref}"


def expected_seed_sha() -> str:
    """Re-plant the deterministic seed in a temp dir and return its exact commit SHA."""
    with tempfile.TemporaryDirectory() as tmp:
        seed_repo = seed_issues.plant(Path(tmp))
        head = git(seed_repo, "rev-parse", "HEAD")
        if head.returncode != 0 or not head.stdout.strip():
            sys.exit(f"could not compute expected seed commit SHA: {head.stderr.strip()}")
        return head.stdout.strip()


def _zip_strict(left: list, right: list) -> list[tuple]:
    if len(left) != len(right):
        raise ValueError(f"length mismatch: {len(left)} != {len(right)}")
    return list(zip(left, right))


def check_boundary(repo: Path) -> int:
    if not (repo / ".git").exists():
        print(f"sample-repo not found at {repo.name}/ (run `make seed` first)", file=sys.stderr)
        return 2

    failures: list[str] = []

    print("$ git -C sample-repo status --porcelain")
    main_status = git(repo, "status", "--porcelain")
    if main_status.returncode != 0:
        print(f"git status failed: {main_status.stderr.strip()}", file=sys.stderr)
        return 2
    if main_status.stdout.strip():
        print(main_status.stdout.rstrip())
        failures.append("main checkout has uncommitted or untracked changes")

    print("$ git -C sample-repo worktree list")
    wt_list = git(repo, "worktree", "list", "--porcelain")
    if wt_list.returncode != 0:
        print(f"git worktree list failed: {wt_list.stderr.strip()}", file=sys.stderr)
        return 2
    worktrees = parse_worktrees(wt_list.stdout)
    if not worktrees:
        print("no worktrees returned by git", file=sys.stderr)
        return 2

    main_wt = worktrees[0]
    bot_wts = worktrees[1:]
    print(format_worktree("<main-checkout>", main_wt))

    labels = [
        "<bot-worktree>" if len(bot_wts) == 1 else f"<bot-worktree-{i}>"
        for i in range(1, len(bot_wts) + 1)
    ]
    if not bot_wts:
        print("no bot worktree listed")
    else:
        for label, wt in _zip_strict(labels, bot_wts):
            print(format_worktree(label, wt))

        for label, wt in _zip_strict(labels, bot_wts):
            print(f"$ git -C {label} status --porcelain")
            wt_status = git(wt.path, "status", "--porcelain")
            if wt_status.returncode != 0:
                failures.append(f"{label}: git status failed")
            elif wt_status.stdout.strip():
                print(wt_status.stdout.rstrip())
                failures.append(f"{label} has uncommitted or untracked changes")

    print("$ git -C sample-repo log --oneline --branches")
    branches_log = git(repo, "log", "--oneline", "--branches")
    if branches_log.returncode != 0:
        print(f"git log failed: {branches_log.stderr.strip()}", file=sys.stderr)
        return 2
    if branches_log.stdout.strip():
        print(branches_log.stdout.rstrip())

    seed_sha = expected_seed_sha()
    head_rev = git(repo, "rev-parse", "HEAD")
    head_sha = head_rev.stdout.strip()
    if head_rev.returncode != 0 or head_sha != seed_sha:
        failures.append(
            f"main checkout HEAD ({head_sha[:7]}) does not match the seed commit ({seed_sha[:7]})"
        )

    refs = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    if refs.returncode != 0:
        failures.append("cannot list local branches in refs/heads")
    else:
        for branch in refs.stdout.splitlines():
            tip = git(repo, "rev-parse", f"refs/heads/{branch}")
            tip_sha = tip.stdout.strip()
            if tip.returncode != 0 or tip_sha != seed_sha:
                failures.append(
                    f"branch '{branch}' ({tip_sha[:7]}) does not match the seed commit "
                    f"({seed_sha[:7]})"
                )

    for label, wt in _zip_strict(labels, bot_wts):
        if wt.branch is None and wt.head != seed_sha:
            failures.append(
                f"{label} (detached HEAD {wt.head[:7]}) does not match the seed commit "
                f"({seed_sha[:7]})"
            )

    if git(repo, "rev-parse", "--quiet", "--verify", "refs/stash").returncode == 0:
        failures.append(
            "refs/stash exists (a stashed write is present; see `git -C sample-repo stash list`)"
        )

    if failures:
        for reason in failures:
            print(f"approval boundary check failed: {reason}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo",
        type=Path,
        default=ROOT / "sample-repo",
        help="path to sample-repo (default: ./sample-repo)",
    )
    args = parser.parse_args(argv)
    return check_boundary(args.repo)


if __name__ == "__main__":
    sys.exit(main())
