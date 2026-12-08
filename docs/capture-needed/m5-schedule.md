# NEEDS HUMAN CAPTURE (m5-schedule, partial)

`docs/run-usage-footer.png` has been captured from a real signed-in run (2026-12-08 12:29 -05:00:
`auto · 1.02 credits · 1m 4s`, all 6 findings). `docs/schedule-row.png` still needs a human
capture on a signed-in Kiro Crew, so `make check-captures` keeps listing it.

| Save as | What it must show | Status |
| --- | --- | --- |
| `docs/schedule-row.png` | Bot Profile card, Schedules tab: the daily schedule with **America/Bogota** visible | NEEDS HUMAN CAPTURE |
| `docs/run-usage-footer.png` (879x458) | The run row after **Run now**, with the usage footer: elapsed time, credits, model | done |

**12:29 run report evidence (text summary; screenshot not committed because it displays the real
job id):** the `Dec 8, 2026, 12:29 PM` `Cron: kiro-crew-first-bot-daily` (`Kind: Cron Job
(<job_id>)`) report shows the bot saying `"The skill is not in the installed set. Let me look for
it directly in the project workspace and in the bot's directory. Now I have the skill. Let me run
each of the six checks fresh. All six checks done."` followed by all six findings (`HYG-001`
through `HYG-006`, `6 findings`). That confirms the 6/6 result came from the explicit prompt
before `make install-skill` was first run at 12:33.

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
