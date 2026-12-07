#!/usr/bin/env python3
"""Remove this repo's cron schedules (best effort), or print the manual step.

`make clean` calls this first. It reads `kirocrew cron list`, removes every job named like the ones
this repo creates (the bot's daily schedule and the zero-token job) with
`kirocrew cron remove <id>`, and prints the manual Schedules step whenever it cannot do that.
A forgotten schedule keeps spending credits, so the manual step is never silent.

Exit 0: removed, or nothing to remove, or the CLI cannot be used (manual step printed).
Exit 1: a job was found but `cron remove` failed.
"""

from __future__ import annotations

import re
import shutil
import subprocess  # noqa: S404  # nosec B404
import sys

JOB_NAMES = ("daily-repo-hygiene", "hygiene-checks")
MANUAL_STEP = (
    "manual step: open the dashboard, Bots, your bot, Profile card, Schedules, and delete the "
    "daily-repo-hygiene schedule (kirocrew cron list shows only what the CLI can see)"
)
# kirocrew 0.14.3 prints:  "  <icon> <8-hex id>  <name>  (<schedule>)  [folder: ...]"
JOB_LINE = re.compile(r"^\s*\S+\s+(?P<id>[0-9a-f]{8})\s+(?P<name>.+?)\s{2,}\(")


def parse_jobs(listing: str) -> list[tuple[str, str]]:
    return [(m["id"], m["name"]) for line in listing.splitlines() if (m := JOB_LINE.match(line))]


def run(exe: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603  # nosec B603
        [exe, *args], capture_output=True, text=True, timeout=60, check=False
    )


def remove_schedules(names: tuple[str, ...] = JOB_NAMES, runner=run, which=shutil.which) -> int:
    exe = which("kirocrew")
    if exe is None:
        print("kirocrew is not on PATH, so no schedule was removed.")
        print(MANUAL_STEP)
        return 0
    try:
        listing = runner(exe, "cron", "list")
    except (OSError, subprocess.TimeoutExpired) as err:
        print(f"kirocrew cron list failed ({err}), so no schedule was removed.")
        print(MANUAL_STEP)
        return 0
    if listing.returncode != 0:
        print("kirocrew cron list failed (is the gateway running?), so no schedule was removed.")
        print(MANUAL_STEP)
        return 0
    jobs = [(job_id, name) for job_id, name in parse_jobs(listing.stdout) if name in names]
    if not jobs:
        print("no matching job in kirocrew cron list; nothing to remove with the CLI.")
        print(MANUAL_STEP)
        return 0
    failed = 0
    for job_id, name in jobs:
        done = runner(exe, "cron", "remove", job_id)
        if done.returncode == 0:
            print(f"removed schedule {name} ({job_id})")
        else:
            failed += 1
            print(
                f"could not remove {name} ({job_id}): {done.stderr.strip() or done.stdout.strip()}"
            )
    if failed:
        print(MANUAL_STEP)
    return 1 if failed else 0


def main() -> int:
    return remove_schedules()


if __name__ == "__main__":
    sys.exit(main())
