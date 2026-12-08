# NEEDS HUMAN CAPTURE (m9-credits)

Two things need a signed-in Kiro Crew on a Free-tier account, so they were not produced in the
build environment, and nothing here is made up:

| What | Where | Tracked by |
| --- | --- | --- |
| At least 3 logged runs (1+ scheduled, 1+ manual), each with a credits value | `credits-log.csv` and `runs.log` | `make check-captures` |
| Credits used over an idle hour with no runs | `docs/credits.md`, "Measured numbers" | `make check-captures` (marker) |
| The measured numbers and the recommended fallback | `docs/credits.md`, section "Measured numbers" | `make check-captures` (marker) |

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
