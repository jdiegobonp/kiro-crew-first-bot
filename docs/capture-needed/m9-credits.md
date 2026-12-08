# NEEDS HUMAN CAPTURE (m9-credits, partial)

Four real manual runs (2026-12-08, `auto`, `usage-footer`: `0.81`, `0.45`, `0.42`, `1.02` credits;
`kirocrew usage` total `2.70` credits / 4 turns; cancelled run `0` credits) are logged in
`credits-log.csv` / `runs.log` and recorded in `docs/credits.md`. Two items still need a signed-in
Free-tier run, so `make check-captures` keeps listing both `credits-log.csv` (needs at least one
`scheduled` run) and `docs/credits.md` (marker stays until the scheduled run and idle-hour end
reading are filled in):

| What | Where | Status |
| --- | --- | --- |
| 4 manual runs (`0.81`, `0.45`, `0.42`, `1.02`, `auto`, `usage-footer`) | `credits-log.csv`, `runs.log`, `docs/credits.md` | done |
| At least 1 real **scheduled** run (`TRIGGER=scheduled`) | `credits-log.csv` and `runs.log` | NEEDS HUMAN CAPTURE |
| Idle-hour end reading (started `2026-12-08 12:40 -05:00` at `2.70` credits) | `docs/credits.md`, "Measured numbers" | NEEDS HUMAN CAPTURE |
| Final recommended fallback after scheduled + idle capture | `docs/credits.md`, "Measured numbers" | NEEDS HUMAN CAPTURE |

Checklist and exact commands:

```bash
make setup && kirocrew gateway            # terminal 1
make seed
# Dashboard: the bot from bot/BOT.md (Reads, Heartbeat off) with its daily schedule.
# For each run (one scheduled, one or more Run now), read the credits from the run's usage footer,
# the bot's Goals tab, or Settings > Overview > Usage, then log it right away:
make log-credits CREDITS=<number> MODEL=<model> TRIGGER=manual SOURCE=usage-footer
make log-credits CREDITS=<number> MODEL=<model> TRIGGER=scheduled SOURCE=usage-footer
make log-credits CREDITS=<number> MODEL=<model> TRIGGER=manual SOURCE=goals-tab
# Idle check: leave the bot idle (no runs, no schedule firing) for an hour. Note Settings > Overview >
# Usage before and after, and record both in the idle-hour row of docs/credits.md.
make check-credits-log                    # exits 0: rows match runs.log
python3 scripts/log_credits.py --summary  # average per run and runs per 50-credit month
kirocrew usage                            # cross-check the totals
# Edit docs/credits.md: fill the table from --summary, name the recommended fallback, delete the
# NEEDS HUMAN CAPTURE paragraph. If Free-tier runs failed or ran out of credits, record that instead.
make check-captures                       # exits 0 once every capture exists
```

Log one row per run, as it happens: a skipped run makes the average look cheaper than it is.
Also note in the PR whether a Free-tier model could be pinned for the bot (fallback 1), and the
answers to the cron questions in `docs/credits.md`. Do not include account names, emails or tokens.
Delete this file once the measurements are in.
