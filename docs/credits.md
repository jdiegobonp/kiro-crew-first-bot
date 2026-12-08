# What a bot run costs on the Free tier

Kiro Free is $0 with 50 credits per month, rate-limited Free-tier models and no add-on credits
(https://kiro.dev/pricing/). Crew's docs say model calls, worker activity and scheduled runs
consume credits, but no source states what one bot run costs or whether 50 credits cover a daily
bot. So this repo measures it. Nothing below is an estimate presented as a measurement.

## Measured numbers

NEEDS HUMAN CAPTURE (m9-credits): not measured. It needs a signed-in Kiro Crew with a Free-tier
account and at least three real bot runs (at least one scheduled, at least one manual). Nothing
here is made up. Steps: `docs/capture-needed/m9-credits.md`. Replace this section with the output
of `python3 scripts/log_credits.py --summary` and the fields below, and remove this paragraph.

| Field | Value |
| --- | --- |
| Runs logged (scheduled / manual) | `<n> (<s> / <m>)` |
| Model | `<model shown in the usage footer>` |
| Average credits per run | `<from --summary>` |
| Credits used over an idle hour, no runs (Settings > Overview > Usage before and after) | `<before / after>` |
| Runs per 50-credit month | `<from --summary>` |
| Recommended fallback | `<model pin, weekly, manual only, or zero-token job>` |
| If runs failed or credits ran out | `<say so here instead of the numbers>` |

## Idle wake-ups

The bot's Schedules tab shows a "Watching its tasks" row (Running, wakes when a task reports back
or every 5 min) next to Heartbeat. Whether those idle checks spend credits is unverified. The
idle-hour row in the table above is how to find out; if it is not zero, per-run rows in
`credits-log.csv` understate the monthly cost.

## Where to read the credits

After each run, copy the number from one of three places and log it with `make log-credits`:

- the run's usage footer on the Schedule page (elapsed time, credits, model), `--source usage-footer`
- the bot's Goals tab (Crew 0.13.0+), `--source goals-tab`
- Settings > Overview > Usage, `--source settings-usage`

```bash
make log-credits CREDITS=<number> MODEL=<model> TRIGGER=manual            # or TRIGGER=scheduled
make check-credits-log                                                    # rows match runs.log
python3 scripts/log_credits.py --summary
```

`make log-credits` appends exactly one row to `credits-log.csv` and one line to `runs.log`, and
refuses an empty or non-numeric credits value. `make check-credits-log` exits 0 only when both
files have the same number of runs and every row has a credits value.

## If 50 credits are not enough: four fallbacks

In order of how little they change:

1. **Pin a low-multiplier model.** The model page (https://kiro.dev/docs/models/) lists Qwen3 Coder
   Next at 0.05x and MiniMax M2.1 at 0.15x, both with the Free tier marked available, against
   Auto at 1.0x. Whether Crew lets you pin them for a bot and its workers is **unverified**
   (`kirocrew models` needs a signed-in account; `kirocrew cron add --model` exists for cron
   wakes). If you cannot pin one, stay on Auto.
2. **Run weekly.** One seventh of the runs: change the schedule's day and time in the bot's
   Schedules tab.
3. **Manual trigger only.** Delete the schedule and use Run now when you want a report.
4. **Move the checks out of the model.** Every check here is deterministic. A cron job with
   `--command` (or `--script`) runs without a model call, so it costs no credits. Keep the bot
   for summarizing only.

Fallback 4, a zero-token job. Run it from the repo root so `$PWD` is this repo. The report is the
job's output, read with `cron history`:

```bash
# region snippet:zero-token-cron-job
kirocrew cron add kiro-crew-first-bot-hygiene-checks "" \
  --cron "0 7 * * *" --timezone America/Bogota \
  --command "cd \"$PWD\" && python3 scripts/hygiene_checks.py sample-repo" --timeout 120
kirocrew cron list                  # find the job id (remove it later: kirocrew cron remove <id>)
kirocrew cron trigger <job_id>      # fire it now
kirocrew cron history <job_id>      # the output is the report: no model call, no credits
# Use --cron with the timezone (an --every interval refuses it). Never add --approval-mode auto.
# endregion snippet:zero-token-cron-job
```

Real output of that flow, run on Crew 0.14.3 (Linux, signed out, local gateway) with the command
as written above, trimmed (`...` marks removed JSON fields). The job was added, fired with
`cron trigger`, and `cron history` showed `success` with the six finding lines as its output. Not
verified: a run fired by the 07:00 schedule itself, a repo path that contains a space (the quotes
are there for it), and combining `--agent` with `--command` (the CLI refuses it).

```text
$ kirocrew cron add kiro-crew-first-bot-hygiene-checks "" --cron "0 7 * * *" --timezone America/Bogota --command "cd \"$PWD\" && python3 scripts/hygiene_checks.py sample-repo" --timeout 120
Added job: db5586e2 (kiro-crew-first-bot-hygiene-checks) [At 7:00 AM -05]
$ kirocrew cron list
  ✅ db5586e2  kiro-crew-first-bot-hygiene-checks  (At 7:00 AM -05)  [folder: (none)]
      owner: none (manage from CLI or the dashboard Schedule page)
$ kirocrew cron trigger db5586e2
Triggered job: kiro-crew-first-bot-hygiene-checks (db5586e2)
$ kirocrew cron history db5586e2 --json
{
  "runs": [
    {
      ...
      "trigger": "manual",
      ...
      "duration_ms": 221,
      "status": "success",
      "summary": "HYG-001  config/settings.env:3\nHYG-002  requirements.txt:2\nHYG-003  README.md:6\nHYG-004  src/app.py:7\nHYG-005  data/export.csv:1\nHYG-006  scripts/build.sh:1\n",
      "error": "",
      ...
    }
  ],
  ...
}
$ kirocrew cron remove db5586e2
Removed job: db5586e2
$ kirocrew cron list
No cron jobs.
```

That job output is not the bot's report, so do not save it as `reports/latest.md`.
