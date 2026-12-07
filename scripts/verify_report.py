#!/usr/bin/env python3
"""Check a saved bot report against the answer key written by `make seed`.

Exit 0 only when every issue in expected-issues.json appears in the report as a finding line
(`<issue-id>  <file>:<line>`) with the key's ID, file and line. Findings beyond the key are
ignored, so a bot can learn new checks without the grader changing. Exit 1: an ID is missing or
reported at the wrong place. Exit 2: a file is unusable.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# region snippet:verify-report-core
FINDING = re.compile(r"^[\s>*`-]*(HYG-\d+)`?\s+(\S+):(\d+)", re.MULTILINE)


def verify(expected: dict[str, tuple[str, int]], report_text: str) -> int:
    """Print the score and what is missing; 0 only if every ID is found at its file and line."""
    # Bots may print paths from sample-repo/ or ./; the key holds repo-relative paths.
    found = {
        (i, f.removeprefix("./").removeprefix("sample-repo/"), int(n))
        for i, f, n in FINDING.findall(report_text)
    }
    seen = {i for i, _f, _n in found}
    missing = sorted(i for i, (f, n) in expected.items() if (i, f, n) not in found)
    print(f"{len(expected) - len(missing)}/{len(expected)} issues reported")
    absent = [i for i in missing if i not in seen]
    if absent:
        print("missing: " + ", ".join(absent))
    for i in missing:
        if i in seen:
            print(f"wrong location: {i} (expected {expected[i][0]}:{expected[i][1]})")
    return 1 if missing else 0


# endregion snippet:verify-report-core


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=ROOT / "reports" / "latest.md")
    parser.add_argument("--expected", type=Path, default=ROOT / "expected-issues.json")
    args = parser.parse_args(argv)

    try:
        key = json.loads(args.expected.read_text(encoding="utf-8"))
        expected = {item["id"]: (item["file"], int(item["line"])) for item in key}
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
