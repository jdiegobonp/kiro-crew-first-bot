#!/usr/bin/env python3
"""Plant six deterministic hygiene issues in sample-repo/ and write expected-issues.json.

sample-repo/ is its own git repository (generated, gitignored here) with the planted state
committed, so `git -C sample-repo status --porcelain` is empty until something edits it.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess  # noqa: S404  # nosec B404
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED_EMAIL = "seed@example.invalid"
SEED_MESSAGE = "seed: sample repo with six planted hygiene issues"

# region snippet:seed-issue-catalog
# (issue_id, what is wrong, file planted in sample-repo/, text that marks the line)
ISSUES = [
    ("HYG-001", "fake AWS key pattern", "config/settings.env", "AKIAIOSFODNN7EXAMPLE"),
    ("HYG-002", "unpinned dependency", "requirements.txt", "requests"),
    ("HYG-003", "broken relative Markdown link", "README.md", "](docs/setup.md)"),
    ("HYG-004", "TODO without an issue reference", "src/app.py", "# TODO: "),
    ("HYG-005", "file over 1 MB", "data/export.csv", None),
    ("HYG-006", "CRLF line endings", "scripts/build.sh", None),
]
# endregion snippet:seed-issue-catalog

BIG_FILE_ROWS = 110_000


def sample_files() -> dict[str, bytes]:
    """Every file of sample-repo/. Clean files sit next to the six planted problems."""
    big = "id,value\n" + "\n".join(f"{n},{n * 7919 % 100003:08d}" for n in range(BIG_FILE_ROWS))
    return {
        "README.md": (
            b"# Demo service\n\nA tiny service used to practice repo hygiene checks.\n\n"
            b"- [Usage notes](docs/usage.md)\n- [Setup guide](docs/setup.md)\n"
        ),
        "docs/usage.md": b"# Usage\n\nRun `python src/app.py`.\n",
        "requirements.txt": b"click==8.1.7\nrequests\n",
        "src/app.py": (
            b'"""Demo service."""\n\n# TODO(#12): replace print with logging\n\n\n'
            b'def main():\n    # TODO: handle retries\n    print("hello")\n\n\n'
            b'if __name__ == "__main__":\n    main()\n'
        ),
        "config/settings.env": (
            b"# Demo settings. Values below are placeholders.\n"
            b"APP_ENV=development\nAWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
        ),
        "data/export.csv": big.encode(),
        "scripts/build.sh": b"#!/bin/sh\r\necho building\r\n",
    }


def git(repo: Path, *args: str) -> None:
    exe = shutil.which("git")
    if exe is None:
        sys.exit("git is required")
    identity = ["-c", "user.name=seed", "-c", f"user.email={SEED_EMAIL}"]
    config = ["-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]
    env = {
        "GIT_AUTHOR_NAME": "seed",
        "GIT_AUTHOR_EMAIL": SEED_EMAIL,
        "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
        "GIT_COMMITTER_NAME": "seed",
        "GIT_COMMITTER_EMAIL": SEED_EMAIL,
        "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
    }
    subprocess.run(  # noqa: S603  # nosec B603
        [exe, "-C", str(repo), *identity, *config, *args],
        check=True,
        capture_output=True,
        env={**os.environ, **env},
    )


# region snippet:seed-write-expected
def line_of(path: Path, marker: str | None) -> int:
    """1-based line holding the marker; whole-file issues point at line 1."""
    if marker is None:
        return 1
    lines = path.read_bytes().decode("utf-8").splitlines()
    return next(n for n, text in enumerate(lines, 1) if marker in text)


def write_expected(repo: Path, out: Path) -> list[dict]:
    """Answer key: no clocks or randomness and ids sorted, so a re-run writes the same bytes."""
    key = [
        {"id": issue_id, "file": rel, "line": line_of(repo / rel, marker)}
        for issue_id, _what, rel, marker in sorted(ISSUES)
    ]
    out.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    return key


# endregion snippet:seed-write-expected


def plant(root: Path) -> Path:
    repo = root / "sample-repo"
    if repo.is_symlink():
        sys.exit(f"refusing to replace a symlink: {repo}")
    if repo.exists():
        shutil.rmtree(repo)
    for rel, data in sample_files().items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o644)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", SEED_MESSAGE)
    return repo


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="directory that holds sample-repo/")
    args = parser.parse_args(argv)

    repo = plant(args.root)
    key = write_expected(repo, args.root / "expected-issues.json")
    print(f"planted {len(key)} issues in sample-repo/")
    for item in key:
        print(f"{item['id']}  {item['file']}:{item['line']}")
    print(f"wrote expected-issues.json ({len({i['id'] for i in key})} IDs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
