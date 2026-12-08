#!/usr/bin/env python3
"""List the evidence a human must capture on a signed-in Kiro Crew run.

Exit 0 only when every capture exists and no NEEDS HUMAN CAPTURE marker is left. CI does not
run this (it needs a real bot run); run `make check-captures` before tagging the article release.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import log_credits

ROOT = Path(__file__).resolve().parent.parent
MARKER = "NEEDS HUMAN CAPTURE"

BOT_READ_RUN = "docs/transcripts/bot-read-run.txt"
CREDITS_LOG = "credits-log.csv"
SIX_IDS = [f"HYG-00{n}" for n in range(1, 7)]

# (milestone, file, guide that says exactly what to capture)
CAPTURES = [
    ("m1-install", "docs/transcripts/doctor-status.txt", "docs/transcripts/doctor-status.txt"),
    ("m4-bot-setup", "docs/permissions-reads.png", "docs/capture-needed/m4-screenshots.md"),
    ("m4-bot-setup", "docs/heartbeat-disabled.png", "docs/capture-needed/m4-screenshots.md"),
    ("m5-schedule", "docs/schedule-row.png", "docs/capture-needed/m5-schedule.md"),
    ("m5-schedule", "docs/run-usage-footer.png", "docs/capture-needed/m5-schedule.md"),
    ("m6-verify", BOT_READ_RUN, "docs/capture-needed/m6-bot-read-run.md"),
    ("m6-verify", "docs/transcripts/verify-report.txt", "docs/capture-needed/m6-bot-read-run.md"),
    ("m7-memory", "docs/transcripts/memory-correction.txt", "docs/capture-needed/m7-memory.md"),
    (
        "m8-approval-boundary",
        "docs/approval-card.png",
        "docs/capture-needed/m8-approval-boundary.md",
    ),
    (
        "m8-approval-boundary",
        "docs/transcripts/approval-boundary.txt",
        "docs/capture-needed/m8-approval-boundary.md",
    ),
    ("m9-credits", CREDITS_LOG, "docs/capture-needed/m9-credits.md"),
    ("m9-credits", "docs/credits.md", "docs/capture-needed/m9-credits.md"),
]


def reports_all_six(text: str) -> bool:
    """A bot-read capture counts only if it holds a finding line for each seeded ID."""
    return all(re.search(rf"^[\s>*`-]*{i}\s+\S+:\d+", text, re.MULTILINE) for i in SIX_IDS)


def missing(root: Path = ROOT) -> list[tuple[str, str, str]]:
    todo = []
    for milestone, rel, guide in CAPTURES:
        path = root / rel
        if not path.exists():
            todo.append((milestone, rel, guide))
        elif path.suffix in {".txt", ".md"} and MARKER in path.read_text(encoding="utf-8"):
            todo.append((milestone, rel, guide))
        elif rel == CREDITS_LOG and log_credits.release_problems(path, root / "runs.log"):
            todo.append((milestone, rel, guide))
        elif rel == BOT_READ_RUN and not reports_all_six(path.read_text(encoding="utf-8")):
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
