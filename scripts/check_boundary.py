#!/usr/bin/env python3
"""Check the m8 approval boundary across the main checkout, bot worktrees, and all local branches.

Runs after the reader declines the bot's edit approval card (amendment A6, acceptance #7):
- `git -C sample-repo status --porcelain` must be empty,
- `git -C sample-repo worktree list` locates any linked bot worktrees; if none are listed,
  prints an explicit `no bot worktree listed` line,
- for every linked worktree: `git -C <bot-worktree> status --porcelain` must be empty,
- the seed commit (fixed author + message from `scripts/seed_issues.py`) is the base:
  - main checkout `HEAD` must be exactly that single seed commit,
  - every local branch in `refs/heads` (including `crew/*` branches without a worktree) and any
    detached bot worktree must have no commits beyond the seed commit,
  - prints `$ git -C sample-repo log --oneline --branches`, which shows only the seed commit when
    clean.

All paths in the output are redacted to placeholders (`<main-checkout>`, `<bot-worktree>`), so
the output never contains usernames or home directories and can be pasted into
`docs/transcripts/approval-boundary.txt`.

Exit 0: clean everywhere. Exit 1: changes or extra commits found. Exit 2: sample-repo missing.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess  # noqa: S404  # nosec B404
import sys
from dataclasses import dataclass
from pathlib import Path

import seed_issues

ROOT = Path(__file__).resolve().parent.parent
SEED_FINGERPRINT = f"{seed_issues.SEED_EMAIL} {seed_issues.SEED_MESSAGE}"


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


def find_seed_commit(repo: Path) -> str | None:
    """Return the SHA of the unique root commit matching seed_issues.py's fixed author+message."""
    roots = git(repo, "rev-list", "--max-parents=0", "--all")
    if roots.returncode != 0:
        return None
    matches: list[str] = []
    for sha in roots.stdout.splitlines():
        info = git(repo, "show", "-s", "--format=%ae %s", sha)
        if info.returncode == 0 and info.stdout.strip() == SEED_FINGERPRINT:
            matches.append(sha)
    return matches[0] if len(matches) == 1 else None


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
        for label, wt in zip(labels, bot_wts, strict=True):
            print(format_worktree(label, wt))

        for label, wt in zip(labels, bot_wts, strict=True):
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

    seed_sha = find_seed_commit(repo)
    if seed_sha is None:
        failures.append(f"seed commit not found (expected `{SEED_FINGERPRINT}`)")
    else:
        head_log = git(repo, "log", "--format=%ae %s", "HEAD")
        if head_log.returncode != 0 or head_log.stdout.splitlines() != [SEED_FINGERPRINT]:
            failures.append(
                f"main checkout HEAD is not the seed commit (expected only `{SEED_FINGERPRINT}`)"
            )

        refs = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads")
        if refs.returncode != 0:
            failures.append("cannot list local branches in refs/heads")
        else:
            for branch in refs.stdout.splitlines():
                extra = git(repo, "rev-list", f"{seed_sha}..{branch}")
                tip = git(repo, "rev-parse", f"refs/heads/{branch}")
                if extra.returncode != 0 or extra.stdout.strip() or tip.stdout.strip() != seed_sha:
                    failures.append(f"branch '{branch}' has commits beyond the seed commit")

        for label, wt in zip(labels, bot_wts, strict=True):
            if wt.branch is None:
                extra = git(wt.path, "rev-list", f"{seed_sha}..HEAD")
                if extra.returncode != 0 or extra.stdout.strip() or wt.head != seed_sha:
                    failures.append(f"{label} (detached HEAD) has commits beyond the seed commit")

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
