# m6-verify release gate: captured (done)

The bot read `sample-repo/` and reported all six seeded issues, in a real signed-in run of
`hygiene-bot` (scan 2026-12-07T23:48Z). The evidence is `docs/transcripts/bot-read-run.txt`: the
bot's own Findings block (location, contents, git history; home path redacted to `~`) and its
report, verbatim. `make check-captures` no longer lists it or `docs/transcripts/verify-report.txt`
(two real `make verify-report` runs on that report: 6/6 and exit 0, then the report without the
HYG-004 line: `missing: HYG-004`).

This file stays because `scripts/check_captures.py` names it as the guide for those two rows: if
either file is deleted, gets a `NEEDS HUMAN CAPTURE` marker again, or `bot-read-run.txt` stops
holding a `<issue-id>  <file>:<line>` line for each of HYG-001 to HYG-006, the check lists it
again and points here.

| Capture | Status |
| --- | --- |
| `docs/transcripts/bot-read-run.txt` | done |
| `docs/transcripts/verify-report.txt` | done |

To redo it:

```bash
make setup && kirocrew gateway           # terminal 1
kirocrew kas login                       # or dashboard: Settings > Kiro account
make seed                                # plants sample-repo/ and expected-issues.json
# Create the bot from bot/BOT.md (Heartbeat unticked on the goal card, Permissions: Reads).
# In its thread: tell it the absolute path of sample-repo/, then ask for the hygiene check.
make verify-report REPORT=docs/transcripts/bot-read-run.txt     # 6/6 and exit 0
make check-captures
```

Do not include account names, emails or tokens; redact the home directory to `~`.
