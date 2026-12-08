#!/usr/bin/env python3
"""Check the m8 approval boundary across the main checkout and every linked bot worktree.

Runs after the reader declines the bot's edit approval card (amendment A6, acceptance #7):
- `git -C sample-repo status --porcelain` must be empty,
- `git -C sample-repo worktree list` locates any linked bot worktrees; if none are listed,
  prints an explicit `no bot worktree listed` line,
- for every linked worktree: `git -C <bot-worktree> status --porcelain` must be empty, and the
  worktree's branch must have no commits beyond the main checkout's HEAD.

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
    base_ref = main_wt.branch or main_wt.head
    print(format_worktree("<main-checkout>", main_wt))

    if not bot_wts:
        print("no bot worktree listed")
    else:
        labels = [
            "<bot-worktree>" if len(bot_wts) == 1 else f"<bot-worktree-{i}>"
            for i in range(1, len(bot_wts) + 1)
        ]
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

            target = wt.branch or "HEAD"
            if wt.branch:
                print(f"$ git -C sample-repo log --oneline {base_ref}..{wt.branch}")
                log = git(repo, "log", "--oneline", f"{base_ref}..{wt.branch}")
            else:
                print(f"$ git -C {label} log --oneline {base_ref}..HEAD")
                log = git(wt.path, "log", "--oneline", f"{base_ref}..HEAD")
            if log.returncode != 0:
                failures.append(f"{label}: git log failed for {target}")
            elif log.stdout.strip():
                print(log.stdout.rstrip())
                failures.append(f"{label} ({target}) has commits beyond {base_ref}")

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
