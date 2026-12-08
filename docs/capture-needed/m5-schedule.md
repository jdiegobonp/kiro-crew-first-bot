# NEEDS HUMAN CAPTURE (m5-schedule)

Two screenshots need a signed-in Kiro Crew with the bot from `bot/BOT.md`. They were not
produced in the build environment (no Kiro account); nothing here is faked.

| Save as | What it must show |
| --- | --- |
| `docs/schedule-row.png` | Bot Profile card, Schedules tab: the daily schedule with **America/Bogota** visible |
| `docs/run-usage-footer.png` | The run row after **Run now**, with the usage footer: elapsed time, credits, model |

Checklist and exact commands:

```bash
make setup && kirocrew gateway           # terminal 1
kirocrew kas login                       # interactive sign-in (or dashboard: Settings > Kiro account)
make seed                                # plants sample-repo/ and expected-issues.json
# Dashboard: create the bot (bot/BOT.md), then Profile card > Schedules > New schedule:
#   name kiro-crew-first-bot-daily, 07:00, timezone America/Bogota, agent = your bot
kirocrew cron list                       # is the bot's schedule listed? note the answer in the PR
kirocrew cron trigger <job_id>           # only if it is listed; otherwise use Run now
make check-captures                      # exits 0 once every capture exists
```

Do not include account names, emails or tokens in the screenshots. Delete this file once the
screenshots are in `docs/`.
