#!/usr/bin/env python3
"""Check a saved bot report against the answer key written by `make seed`.

Exit 0 only when every issue ID in expected-issues.json appears in the report as a finding line
(`<issue-id>  <file>:<line>`). IDs the bot reports beyond the key are ignored, so a bot can learn
new checks without the grader changing. Exit 1: IDs missing. Exit 2: a file is unusable.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# region snippet:verify-report-core
FINDING = re.compile(r"^[\s>*`-]*(HYG-\d+)`?\s+\S+:\d+", re.MULTILINE)


def verify(expected_ids: set[str], report_text: str) -> int:
    """Print the score and any missing IDs; 0 only if none are missing. Extras are ignored."""
    missing = sorted(expected_ids - set(FINDING.findall(report_text)))
    print(f"{len(expected_ids) - len(missing)}/{len(expected_ids)} issues reported")
    if missing:
        print("missing: " + ", ".join(missing))
    return 1 if missing else 0


# endregion snippet:verify-report-core


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / "latest.md")
    parser.add_argument("--expected", type=Path, default=ROOT / "expected-issues.json")
    args = parser.parse_args(argv)

    try:
        key = json.loads(args.expected.read_text(encoding="utf-8"))
        expected = {item["id"] for item in key}
    except (OSError, ValueError, TypeError, KeyError) as err:
        print(
            f"cannot read the answer key {args.expected}: {err} (run `make seed`)", file=sys.stderr
        )
        return 2
    if not expected:
        print(f"{args.expected} lists no issues", file=sys.stderr)
        return 2
    try:
        text = args.report.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        print(f"cannot read the report {args.report}: {err}", file=sys.stderr)
        print("save the bot's report there (see README, 'Check its work')", file=sys.stderr)
        return 2
    return verify(expected, text)


if __name__ == "__main__":
    sys.exit(main())
