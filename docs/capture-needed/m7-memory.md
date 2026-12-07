# NEEDS HUMAN CAPTURE (m7-memory)

`docs/transcripts/memory-correction.txt` must show a correction given in the bot thread and the
next run's report with the new check **alongside the six original findings**. That needs a
signed-in Kiro Crew and a real bot run, so it was not produced in the build environment and
nothing here is faked.

Checklist and exact commands:

```bash
make setup && kirocrew gateway           # terminal 1
make seed                                # plants sample-repo/ and expected-issues.json
# Dashboard: the bot from bot/BOT.md (Reads, Heartbeat off) has done one run (Run now).
# In the bot's thread, type exactly:
#   also flag files without a trailing newline
# If an approval card appears for the memory/notes write, APPROVE it (it is the bot's own memory,
#   not sample-repo) and note that it appeared: the docs do not say whether Reads raises one.
# Profile card > Profile > Memory (or Notes): copy the entry that records the correction.
# Trigger the next run (Run now) and save its report lines as reports/latest.md.
make verify-report                       # must still print 6/6 and exit 0
grep -c '^HYG-007' reports/latest.md     # the new check is present
make check-captures                      # exits 0 once every capture exists
# Paste into the transcript, in order: the correction, a `Memory/Notes:` line with the entry,
# then the next run's report lines.
```

What a correct next-run report looks like. Reference only: this is the output of the repo's
own checker, not of the bot. The bot's wording and line numbers for the new check may differ:

```text
HYG-001  config/settings.env:3
HYG-002  requirements.txt:2
HYG-003  README.md:6
HYG-004  src/app.py:7
HYG-005  data/export.csv:1
HYG-006  scripts/build.sh:1
HYG-007  data/export.csv:1
```

`HYG-007` is the next ID after the six seeded ones, as `skills/repo-hygiene/SKILL.md` asks for a
check added later. In the seeded `sample-repo/` exactly one file lacks a trailing newline:
`data/export.csv`. A report without any line for that file means the memory did not carry over.

Do not include account names, emails or tokens in the transcript. Delete this file once the real
transcript is in `docs/transcripts/memory-correction.txt`.
