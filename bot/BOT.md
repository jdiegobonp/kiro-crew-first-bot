# Bot setup: hygiene-bot

This file is the source of truth for the bot's goal and settings, so the bot can be recreated by
hand and reviewed in a diff. Create it in the dashboard: Bots, New bot.

<!-- region snippet:bot-goal-settings -->
## Bot: hygiene-bot

**Goal (ongoing):** keep sample-repo hygienic; report, never fix. On the goal card, **untick the
Heartbeat checkbox before approving** (it starts ticked).

**Milestones (approve the bot's proposed milestones; edit them to match these):**
1. Every run reports all six seeded issues in the skill's fixed format.
2. A correction given in the thread shows up in the next run's report.
3. Nothing in sample-repo is ever modified; any edit waits on an approval card.

| Setting | Value | Where |
| --- | --- | --- |
| Permissions | **Reads** (new bots start in Trust) | Profile card, Settings, Permissions |
| Heartbeat | **Off** (untick it on the goal card before approving) | Profile card, Schedules, first row |
| Schedule | One daily run at 07:00, timezone America/Bogota | Profile card, Schedules, New schedule |
| Skill | repo-hygiene | Settings, Skills |

Reads is set by hand and verified with a screenshot every time. A `.kirobot` export excludes the
approval mode (and memory), so importing a bot never restores Reads.
<!-- endregion snippet:bot-goal-settings -->

## Details outside the snippet

- **Check-ins** (Profile card, Goals) stay off, their default. The wake-ups you control are the
  daily schedule above and Run now. The Schedules tab also shows a built-in "Watching its tasks"
  row (wakes when a task reports back or every 5 min); whether its idle wakes cost credits is
  unverified (`docs/credits.md`).
- **Schedule prompt:** run `make install-skill` first (prerequisite before scheduling), then use an
  absolute path placeholder and point explicitly at the skill:
  `Load and follow skills/repo-hygiene/SKILL.md. Run the repo-hygiene checklist on <abs-path>/sample-repo and report the findings.`
  In the real 12:29 run (triggered by hand, `docs/run-usage-footer.png`; report text noted in
  `docs/capture-needed/m5-schedule.md`), `make install-skill` had not been run yet (first run at
  12:33), so the bot said "The skill is not in the installed set" and the 6/6 result came from the
  explicit prompt; the installed skill + prompt combination is not yet tested on a run.
- **Model:** leave the default until the credit measurement says otherwise (see
  `docs/credits.md`).
- **Where the repo is:** tell the bot the absolute path of your `sample-repo/` in its first
  message. Per https://kiro.dev/docs/crew/bots/how-bots-work/: Reads "allows reads without
  approval" and asks before other changes; a bot working in a Git repository gets its own Git
  working tree and branch (Crew 0.12.0+); and that working tree and memory isolation are not a
  filesystem permission boundary: file access depends on the permission mode. So the bot
  may read your checkout or its own working-tree copy. Confirm in the Tools panel on the first
  run which path it read. **Captured fact:** in the m6 run the bot read the user's own checkout
  (`sample-repo/` in the repo) and reported 6/6; see `docs/transcripts/bot-read-run.txt`.
- **Heartbeat check:** in the Schedules tab the Heartbeat row should read as disabled; capture
  it as `docs/heartbeat-disabled.png`.
- **Permissions check:** Profile card, Settings, Permissions should show Reads; capture it as
  `docs/permissions-reads.png`.
- **`.kirobot` export:** `make bot-export` writes `bot/hygiene-bot.kirobot`, a hand-built file
  with the goal, rules, skill and the daily schedule. It is an optional convenience and not a
  UI export; importing it raises an approval card and leaves Permissions at Crew's default.
