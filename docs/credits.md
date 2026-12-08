# What a bot run costs on the Free tier

Kiro Free is $0 with 50 credits per month, rate-limited Free-tier models and no add-on credits
(https://kiro.dev/pricing/). Crew's docs say model calls, worker activity and scheduled runs
consume credits, but no source states what one bot run costs or whether 50 credits cover a daily
bot. So this repo measures it. Nothing below is an estimate presented as a measurement.

## Measured numbers

Four manual runs were captured on 2026-12-08 (Bogotá, `-05:00`) on Kiro Free using model `auto`,
logged in `credits-log.csv` and `runs.log` (`make check-credits-log` passes: 4 runs). Timestamps
in `credits-log.csv` (`:00Z`) are at **minute precision, from each run's usage-footer clock**
rather than exact second-level start times.

**Why the captures say "Cron Job Result" while `credits-log.csv` logs `manual`:** Kiro labels every
run of a schedule `Cron Job Result` (`Kind: Cron Job (<job_id>)`), including runs started by hand
with **Run now** or `kirocrew cron trigger <job_id>`. All four runs below were fired by hand on the
recreated `kiro-crew-first-bot-daily` schedule — none was time-triggered — so every row is logged
as `trigger=manual`. The earlier scheduled occurrence was cancelled and cost `0` credits (not
counted as a completed run).

| Time (Bogotá, -05:00) | UTC (`credits-log.csv`) | Trigger | Model | Credits | Duration | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-08 12:24 | `2026-12-08T17:24:00Z` | manual | `auto` | `0.81` | 44s | `usage-footer` |
| 2026-12-08 12:25 | `2026-12-08T17:25:00Z` | manual | `auto` | `0.45` | 10s | `usage-footer` |
| 2026-12-08 12:26 | `2026-12-08T17:26:00Z` | manual | `auto` | `0.42` | 14s | `usage-footer` |
| 2026-12-08 12:29 | `2026-12-08T17:29:00Z` | manual | `auto` | `1.02` | 1m 4s | `usage-footer` |

Real `kirocrew usage` cross-check captured at `2026-12-08 12:40 -05:00` (after the 4 manual runs).
For `2026-12-08` it shows **2.70 credits across 4 turns**, matching the footer sum
`0.81 + 0.45 + 0.42 + 1.02 = 2.70`:

```text
$ kirocrew usage   # 2026-12-08 12:40 -05:00, after the 4 manual runs
Usage 2026-12-02 .. 2026-12-08 (7 days, by day)
Day         Credits  Turns
2026-12-02     0.00      0
2026-12-03     0.00      0
2026-12-04     0.00      0
2026-12-05     0.00      0
2026-12-06     0.00      0
2026-12-07    14.11     31
2026-12-08     2.70      4
TOTAL         16.81     35
```

**m8 approval-boundary chat (not a scheduled run):** a later `kirocrew usage` reading at
`2026-12-08 12:51 -05:00` showed **4.03 credits across 9 turns** for `2026-12-08`, against
**2.70 credits / 4 turns** at `12:40 -05:00` — a difference of **1.33 credits over 5 turns** for
the m8 approval-boundary chat. Because that was an interactive chat rather than a scheduled or
manual cron run, it is not added to `credits-log.csv` (whose schema covers `manual` / `scheduled`
runs, not chat turns).

NEEDS HUMAN CAPTURE (m9-credits): partial. The 4 manual runs and the m8 chat delta above are real,
but a real **time-triggered scheduled** run and the **idle-hour measurement** (not measured yet;
the idle hour restarts after m7) are still to come. Steps: `docs/capture-needed/m9-credits.md`.

| Field | Value |
| --- | --- |
| Manual runs logged (2026-12-08) | `4` (`0.81`, `0.45`, `0.42`, `1.02`; cancelled run: `0` credits) |
| Model | `auto` |
| Average credits per manual run (`--summary`) | `0.675` (`2.70` total / `4` runs; ~`74` runs per 50-credit month on manual runs alone) |
| m8 approval-boundary chat (2026-12-08, `12:40` -> `12:51 -05:00`) | `1.33` credits over `5` turns (`2.70` / `4` turns -> `4.03` / `9` turns; chat only, not in `credits-log.csv`) |
| Scheduled run (`TRIGGER=scheduled`) | `NEEDS HUMAN CAPTURE (<scheduled run credits and duration>)` |
| Credits used over an idle hour, no runs (restarts after m7) | `NEEDS HUMAN CAPTURE (<before / after reading across 1h idle>)` |
| Recommended fallback | `<model pin, weekly, manual only, or zero-token job — after scheduled + idle capture>` |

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
