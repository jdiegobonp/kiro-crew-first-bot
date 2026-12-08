# NEEDS HUMAN CAPTURE (m5-schedule, partial)

`docs/run-usage-footer.png` has been captured from a real signed-in run (2026-12-08 12:29 -05:00:
`auto · 1.02 credits · 1m 4s`, all 6 findings). `docs/schedule-row.png` still needs a human
capture on a signed-in Kiro Crew, so `make check-captures` keeps listing it.

| Save as | What it must show | Status |
| --- | --- | --- |
| `docs/schedule-row.png` | Bot Profile card, Schedules tab: the daily schedule with **America/Bogota** visible | NEEDS HUMAN CAPTURE |
| `docs/run-usage-footer.png` (879x458) | The run row after **Run now**, with the usage footer: elapsed time, credits, model | done |

Checklist and exact commands:

```bash
make setup && kirocrew gateway           # terminal 1
kirocrew kas login                       # interactive sign-in (or dashboard: Settings > Kiro account)
make seed                                # plants sample-repo/ and expected-issues.json
# Dashboard: create the bot (bot/BOT.md), then Profile card > Schedules > New schedule:
#   name kiro-crew-first-bot-daily, 07:00, timezone America/Bogota, agent = your bot
#   prompt: Load and follow skills/repo-hygiene/SKILL.md. Run the repo-hygiene checklist on <abs-path>/sample-repo and report the findings.
kirocrew cron list                       # find <job_id> (recreating a schedule changes its job id)
kirocrew cron trigger <job_id>           # returns 409 if a run is already Waiting in its start window
make check-captures                      # exits 0 once every capture exists
```

Do not include account names, emails or tokens in the screenshots.
