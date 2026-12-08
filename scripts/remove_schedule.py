"""Remove this repo's cron schedules (best effort), and always print the manual Schedules step.

`make clean` calls this. It reads `kirocrew cron list`, prints which jobs it will remove, and runs
`kirocrew cron remove <id>` for each job whose name is one this repo creates. The names are
repo-specific, so another project's job is never matched. It then prints the manual dashboard
step every time, because whether a schedule created in the dashboard shows up in `cron list` is
unverified, and a forgotten schedule keeps spending credits.

Exit 0: removed, or nothing to remove, or the CLI cannot be used. Exit 1: a job was found but
`cron remove` failed.
"""

from __future__ import annotations

import re
import shutil
import subprocess  # noqa: S404  # nosec B404
import sys

BOT_SCHEDULE = "kiro-crew-first-bot-daily"
CLI_JOB = "kiro-crew-first-bot-hygiene-checks"
JOB_NAMES = (BOT_SCHEDULE, CLI_JOB)
MANUAL_STEP = (
    "manual step: open the dashboard, Bots, your bot, Profile card, Schedules, and delete the "
    f"{BOT_SCHEDULE} schedule. Whether a dashboard schedule appears in `kirocrew cron list` is "
    "unverified, so check there even if a job was removed above"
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
    code = remove_listed(names, runner, which)
    print(MANUAL_STEP)
    return code


def remove_listed(names, runner, which) -> int:
    exe = which("kirocrew")
    if exe is None:
        print("kirocrew is not on PATH, so no schedule was removed.")
        return 0
    try:
        listing = runner(exe, "cron", "list")
    except (OSError, subprocess.TimeoutExpired) as err:
        print(f"kirocrew cron list failed ({err}), so no schedule was removed.")
        return 0
    if listing.returncode != 0:
        print("kirocrew cron list failed (is the gateway running?), so no schedule was removed.")
        return 0
    jobs = [(job_id, name) for job_id, name in parse_jobs(listing.stdout) if name in names]
    if not jobs:
        print(f"no job named {' or '.join(names)} in kirocrew cron list; nothing to remove.")
        return 0
    print("will remove, by exact name (other jobs are left alone):")
    for job_id, name in jobs:
        print(f"  {job_id}  {name}")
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
    return 1 if failed else 0


def main() -> int:
    return remove_schedules()


if __name__ == "__main__":
    sys.exit(main())
