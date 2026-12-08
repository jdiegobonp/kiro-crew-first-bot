#!/usr/bin/env python3
"""Refuse `make clean` unless sample-repo/ is the repo `make seed` created, and is unshared.

`make clean` deletes sample-repo/ for good, so this runs first and touches nothing. It passes when
sample-repo/ does not exist, or when all of these hold:

- it is a real directory (not a symlink) with its own `.git/` directory (not a plain folder, not a
  linked worktree),
- `git log` on HEAD prints exactly one line, `<seed email> <seed commit message>`, the fixed
  identity and message that seed_issues.py commits with,
- `git worktree list` shows no worktree other than sample-repo/ itself (a bot's own working tree
  or branch would live in the same `.git/`, and `rm -rf` would delete it),
- it has no local branch besides the one HEAD is on, and no stash (both live only in `.git/`).

Exit 0: safe to clean. Exit 1: refused, with the reason; nothing was changed.
"""

from __future__ import annotations

import shutil
import subprocess  # noqa: S404  # nosec B404
import sys
from pathlib import Path

import seed_issues

ROOT = Path(__file__).resolve().parent.parent
FINGERPRINT = f"{seed_issues.SEED_EMAIL} {seed_issues.SEED_MESSAGE}"


def git(repo: Path, *args: str) -> tuple[int, str]:
    exe = shutil.which("git")
    if exe is None:
        return 127, "git is not on PATH"
    done = subprocess.run(  # noqa: S603  # nosec B603
        [exe, "-C", str(repo), *args], capture_output=True, text=True, check=False
    )
    return done.returncode, done.stdout.strip() or done.stderr.strip()


def problems(repo: Path) -> list[str]:
    if repo.is_symlink():
        return [f"{repo.name}/ is a symlink"]
    if not repo.exists():
        return []
    if not repo.is_dir():
        return [f"{repo.name} is not a directory"]
    if not (repo / ".git").is_dir():
        return [f"{repo.name}/ is not a git repository of its own (no .git directory)"]
    code, log = git(repo, "log", "--format=%ae %s", "HEAD")
    if code != 0:
        return [f"cannot read the git log of {repo.name}/: {log}"]
    if log.splitlines() != [FINGERPRINT]:
        return [
            f"{repo.name}/ is not the repo `make seed` created: its history is not exactly the "
            f"one commit `{FINGERPRINT}`"
        ]
    code, listing = git(repo, "worktree", "list", "--porcelain")
    if code != 0:
        return [f"cannot list the worktrees of {repo.name}/: {listing}"]
    others = [line[9:] for line in listing.splitlines() if line.startswith("worktree ")][1:]
    if others:
        return [
            f"{repo.name}/ has other git worktrees ({', '.join(others)}); deleting it would "
            "destroy them. Remove the bot (or those worktrees) first"
        ]
    code, heads = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads")
    code2, current = git(repo, "symbolic-ref", "--quiet", "--short", "HEAD")
    if code != 0:
        return [f"cannot list the branches of {repo.name}/: {heads}"]
    extra = [b for b in heads.splitlines() if b != (current if code2 == 0 else None)]
    if extra:
        return [
            f"{repo.name}/ has local branches besides the seed's current one "
            f"({', '.join(extra)}); deleting it would destroy their commits. "
            "Remove the bot (or those branches) first"
        ]
    if git(repo, "rev-parse", "--quiet", "--verify", "refs/stash")[0] == 0:
        return [
            f"{repo.name}/ has a git stash (see `git -C {repo.name} stash list`); "
            "deleting it would destroy the stashed changes. Drop or apply the stash first"
        ]
    return []


def main(argv: list[str] | None = None) -> int:
    repo = Path(argv[0]) if argv else ROOT / "sample-repo"
    found = problems(repo)
    for reason in found:
        print(f"make clean refused: {reason}. Nothing was changed.", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
