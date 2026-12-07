#!/usr/bin/env python3
"""Check that the installed Kiro Crew meets a minimum version.

Exit codes: 0 = installed and new enough, 1 = installed but too old,
2 = `kirocrew` not found or its version could not be read.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess  # noqa: S404  # nosec B404
import sys

_VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.]+))?")


def parse_version(text: str) -> tuple[int, int, int, bool]:
    """Return (major, minor, patch, is_release) from text such as 'kirocrew 0.14.3'.

    A pre-release such as 0.15.0-rc.6 sorts below the 0.15.0 release.
    """
    match = _VERSION_RE.search(text)
    if not match:
        raise ValueError(f"no X.Y.Z version found in {text!r}")
    major, minor, patch, pre = match.groups()
    return int(major), int(minor), int(patch), pre is None


def meets_minimum(found: str, minimum: str) -> bool:
    return parse_version(found) >= parse_version(minimum)


def installed_version() -> str | None:
    exe = shutil.which("kirocrew")
    if exe is None:
        return None
    result = subprocess.run(  # noqa: S603  # nosec B603
        [exe, "--version"], capture_output=True, text=True, timeout=60, check=False
    )
    return result.stdout.strip() or None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min", dest="minimum", required=True, help="minimum version, e.g. 0.14.2")
    args = parser.parse_args(argv)

    found = installed_version()
    if found is None:
        print("kirocrew not found on PATH", file=sys.stderr)
        return 2
    try:
        ok = meets_minimum(found, args.minimum)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"{found} (need >= {args.minimum}): {'ok' if ok else 'too old'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
