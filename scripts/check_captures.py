#!/usr/bin/env python3
"""List the evidence a human must capture on a signed-in Kiro Crew run.

Exit 0 only when every capture exists and no NEEDS HUMAN CAPTURE marker is left. CI does not run this
(it needs a real bot run); run `make check-captures` before tagging the article release.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = "NEEDS HUMAN CAPTURE"

# (milestone, file, guide that says exactly what to capture)
CAPTURES = [
    ("m1-install", "docs/transcripts/doctor-status.txt", "PR #1 description (capture checklist)"),
    ("m4-bot-setup", "docs/permissions-reads.png", "docs/capture-needed/m4-screenshots.md"),
    ("m4-bot-setup", "docs/heartbeat-disabled.png", "docs/capture-needed/m4-screenshots.md"),
]


def missing(root: Path = ROOT) -> list[tuple[str, str, str]]:
    todo = []
    for milestone, rel, guide in CAPTURES:
        path = root / rel
        if not path.exists():
            todo.append((milestone, rel, guide))
        elif path.suffix == ".txt" and MARKER in path.read_text(encoding="utf-8"):
            todo.append((milestone, rel, guide))
    return todo


def main() -> int:
    todo = missing()
    for milestone, rel, guide in todo:
        print(f"NEEDS HUMAN CAPTURE {milestone}: {rel} (see {guide})")
    if not todo:
        print("all human captures present")
    return 1 if todo else 0


if __name__ == "__main__":
    sys.exit(main())
