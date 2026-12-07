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
| Runs per 50-credit month | `<from --summary>` |
| Recommended fallback | `<model pin, weekly, manual only, or zero-token job>` |
| If runs failed or credits ran out | `<say so here instead of the numbers>` |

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
kirocrew cron add hygiene-checks "" \
  --cron "0 7 * * *" --timezone America/Bogota \
  --command "cd $PWD && python3 scripts/hygiene_checks.py sample-repo" --timeout 120
kirocrew cron list                  # find the job id (remove it later: kirocrew cron remove <id>)
kirocrew cron trigger <job_id>      # fire it now
kirocrew cron history <job_id>      # the output is the report: no model call, no credits
# Use --cron with the timezone (an --every interval refuses it). Never add --approval-mode auto.
# endregion snippet:zero-token-cron-job
```

Verified on Crew 0.14.3 (Linux): the job was added, fired with `cron trigger`, and `cron history`
showed `success` with the six finding lines as its output. Not verified: a run fired by the 07:00
schedule itself, and combining `--agent` with `--command` (the CLI refuses it).
That job output is not the bot's report, so do not save it as `reports/latest.md`.
