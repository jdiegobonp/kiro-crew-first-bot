#!/usr/bin/env python3
"""Reference implementation of the six hygiene checks. No model, no network.

Prints one finding per line in the report format the skill asks the bot for:
    <issue-id>  <file>:<line>
It is the answer-checker used by the tests and the zero-token cron fallback.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_BYTES = 1024 * 1024
AWS_KEY = re.compile(r"AKIA[0-9A-Z]{16}")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
BARE_TODO = re.compile(r"TODO(?!\(#\d+\))")


def _files(repo: Path):
    for path in sorted(repo.rglob("*")):
        if path.is_file() and ".git" not in path.relative_to(repo).parts:
            yield path


def find_issues(repo: Path) -> list[tuple[str, str, int]]:
    """Return (issue_id, relative file, line) for every finding, sorted."""
    found: list[tuple[str, str, int]] = []
    for path in _files(repo):
        rel = path.relative_to(repo).as_posix()
        raw = path.read_bytes()
        if len(raw) > MAX_BYTES:
            found.append(("HYG-005", rel, 1))
        if b"\r\n" in raw:
            found.append(("HYG-006", rel, 1))
        lines = raw.decode("utf-8", errors="replace").splitlines()
        for n, text in enumerate(lines, 1):
            if AWS_KEY.search(text):
                found.append(("HYG-001", rel, n))
            if rel == "requirements.txt" and text.strip() and "==" not in text:
                if not text.lstrip().startswith("#"):
                    found.append(("HYG-002", rel, n))
            if rel.endswith(".md"):
                for target in LINK.findall(text):
                    local = target.split("#", 1)[0]
                    if local and "://" not in target and not target.startswith("mailto:"):
                        if not (path.parent / local).exists():
                            found.append(("HYG-003", rel, n))
            if BARE_TODO.search(text):
                found.append(("HYG-004", rel, n))
    return sorted(found)


def find_missing_trailing_newline(repo: Path) -> list[tuple[str, str, int]]:
    """HYG-007, the check added by the memory correction: non-empty text files not ending in \\n.

    Whole-file problem, so line 1, as the skill's report format says. Not one of the six seeded
    issues.
    """
    found = []
    for path in _files(repo):
        raw = path.read_bytes()
        if raw and b"\0" not in raw and not raw.endswith(b"\n"):
            found.append(("HYG-007", path.relative_to(repo).as_posix(), 1))
    return found


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    trailing = "--trailing-newline" in args
    args = [a for a in args if a != "--trailing-newline"]
    repo = Path(args[0] if args else "sample-repo")
    if not repo.is_dir():
        print(f"check error: not a directory: {repo}", file=sys.stderr)
        return 2
    try:
        findings = find_issues(repo)
        if trailing:
            findings += find_missing_trailing_newline(repo)
    except OSError as exc:
        print(f"check error: {exc}", file=sys.stderr)
        return 2
    for issue_id, rel, line in findings:
        print(f"{issue_id}  {rel}:{line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
