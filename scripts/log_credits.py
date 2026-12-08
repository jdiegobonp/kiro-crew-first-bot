#!/usr/bin/env python3
"""Record what a Kiro Crew bot run cost: one row per run in credits-log.csv, one line in runs.log.

    python3 scripts/log_credits.py --trigger manual --model auto --credits 0.4 --source usage-footer
    python3 scripts/log_credits.py --check      # rows match runs.log, every credits value set
    python3 scripts/log_credits.py --summary    # average credits per run, runs per 50-credit month

Credits are copied by hand from where Crew shows them: the cron run usage footer, the bot's Goals
tab (0.13.0+), or Settings > Overview > Usage. This script never reads a Kiro account.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "credits-log.csv"
RUNS_LOG = ROOT / "runs.log"
HEADER = ["timestamp", "trigger", "model", "credits", "source"]
TRIGGERS = ("scheduled", "manual")
SOURCES = ("usage-footer", "goals-tab", "settings-usage")
FREE_TIER_CREDITS = 50


def parse_credits(raw: str) -> Decimal:
    text = raw.strip()
    if not text:
        raise ValueError("credits is empty: copy it from the usage footer, Goals tab or Usage")
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"credits is not a number: {raw!r}") from None
    if not value.is_finite() or value < 0:
        raise ValueError(f"credits must be a number >= 0: {raw!r}")
    return value


# region snippet:log-credits-row
def append_row(trigger, model, credits, source, csv_path=CSV_PATH, runs_log=RUNS_LOG, now=None):
    """One row in credits-log.csv and one line in runs.log per run. Empty credits are rejected."""
    value = parse_credits(credits)
    if trigger not in TRIGGERS or source not in SOURCES or not model.strip():
        raise ValueError(f"trigger is {TRIGGERS}, source is {SOURCES}, model is required")
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    new_file = not csv_path.exists() or csv_path.stat().st_size == 0
    with csv_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        if new_file:
            writer.writerow(HEADER)
        writer.writerow([stamp, trigger, model.strip(), str(value), source])
    with runs_log.open("a", encoding="utf-8") as handle:
        handle.write(f"{stamp}  {trigger}  {model.strip()}\n")


# endregion snippet:log-credits-row


def read_rows(csv_path: Path) -> list[dict[str, str]]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def count_runs(runs_log: Path) -> int:
    return sum(1 for line in runs_log.read_text(encoding="utf-8").splitlines() if line.strip())


def check(csv_path: Path = CSV_PATH, runs_log: Path = RUNS_LOG) -> list[str]:
    """Problems that make the log untrustworthy; an empty list means exit 0."""
    for path in (csv_path, runs_log):
        if not path.exists():
            return [f"{path.name} does not exist: nothing has been logged yet"]
    rows = read_rows(csv_path)
    problems = []
    runs = count_runs(runs_log)
    if len(rows) != runs:
        problems.append(
            f"{csv_path.name} has {len(rows)} rows but {runs_log.name} records {runs} runs"
        )
    for number, row in enumerate(rows, 1):
        try:
            parse_credits(row.get("credits") or "")
        except ValueError as err:
            problems.append(f"row {number}: {err}")
    return problems


def release_problems(csv_path: Path = CSV_PATH, runs_log: Path = RUNS_LOG) -> list[str]:
    """What the article needs on top of a consistent log: 3+ runs, scheduled and manual."""
    problems = check(csv_path, runs_log)
    if problems:
        return problems
    triggers = [row["trigger"] for row in read_rows(csv_path)]
    if len(triggers) < 3:
        problems.append(f"{len(triggers)} runs logged, at least 3 are needed")
    for kind in TRIGGERS:
        if kind not in triggers:
            problems.append(f"no {kind} run logged")
    return problems


def summary(csv_path: Path = CSV_PATH) -> list[str]:
    rows = read_rows(csv_path)
    values = [parse_credits(row["credits"]) for row in rows]
    if not values:
        return ["no runs logged"]
    average = sum(values) / len(values)
    kinds = {kind: sum(1 for row in rows if row["trigger"] == kind) for kind in TRIGGERS}
    fit = "unbounded (average is 0)" if average == 0 else str(int(FREE_TIER_CREDITS // average))
    return [
        f"runs: {len(rows)} (scheduled {kinds['scheduled']}, manual {kinds['manual']})",
        f"average credits per run: {average.quantize(Decimal('0.001'))}",
        f"runs per {FREE_TIER_CREDITS}-credit month: {fit}",
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify credits-log.csv vs runs.log")
    parser.add_argument("--release", action="store_true", help="--check plus 3+ runs, both kinds")
    parser.add_argument("--summary", action="store_true", help="print average and projection")
    parser.add_argument("--trigger", choices=TRIGGERS)
    parser.add_argument("--model")
    parser.add_argument("--credits")
    parser.add_argument("--source", choices=SOURCES)
    parser.add_argument("--csv", type=Path, default=CSV_PATH)
    parser.add_argument("--runs-log", type=Path, default=RUNS_LOG)
    args = parser.parse_args(argv)

    if args.check or args.release:
        problems = (release_problems if args.release else check)(args.csv, args.runs_log)
        for problem in problems:
            print(problem, file=sys.stderr)
        if not problems:
            print(f"ok: {count_runs(args.runs_log)} runs match {args.csv.name}")
        return 1 if problems else 0
    if args.summary:
        try:
            print("\n".join(summary(args.csv)))
        except (OSError, ValueError, KeyError) as err:
            print(f"cannot summarise {args.csv}: {err}", file=sys.stderr)
            return 2
        return 0
    if args.trigger is None or args.model is None or args.credits is None or args.source is None:
        parser.error("--trigger, --model, --credits and --source are required to log a run")
    try:
        append_row(args.trigger, args.model, args.credits, args.source, args.csv, args.runs_log)
    except ValueError as err:
        print(f"not logged: {err}", file=sys.stderr)
        return 2
    print(f"logged 1 run to {args.csv.name} and {args.runs_log.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
