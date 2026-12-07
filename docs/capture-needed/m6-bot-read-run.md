# NEEDS HUMAN CAPTURE (release gate, m6-verify)

The whole article rests on the bot reading `sample-repo/` and reporting all six seeded issues.
The docs say Reads "allows reads without approval" and that a bot working in a Git repository gets
its own Git working tree and branch, which is not a filesystem permission boundary
(https://kiro.dev/docs/crew/bots/how-bots-work/). Only a real signed-in run proves the bot reaches
the repo. This cannot be produced in the build environment (no Kiro account); nothing here is
faked. `make check-captures` fails until `docs/transcripts/bot-read-run.txt` shows it.

Checklist and exact commands:

```bash
make setup && kirocrew gateway           # terminal 1
kirocrew kas login                       # or dashboard: Settings > Kiro account
make seed                                # plants sample-repo/ and expected-issues.json
# Create the bot from bot/BOT.md (Heartbeat unticked on the goal card, Permissions: Reads).
# In its thread: tell it the absolute path of sample-repo/, then Run now / ask for the hygiene check.
# Tools panel: note which path the bot read (your checkout, or its own working tree).
# Save the bot's report lines as reports/latest.md
make verify-report                       # 6/6 and exit 0 once m6 is merged
make check-captures                      # exits 0 once every capture exists
```

Paste into `docs/transcripts/bot-read-run.txt`: the path the Tools panel shows, and the bot's
report. The file must contain a line for each of HYG-001 to HYG-006 and no `NEEDS HUMAN CAPTURE`
text. Do not include account names, emails or tokens.
