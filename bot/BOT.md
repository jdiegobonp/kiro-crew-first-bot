# Bot setup: hygiene-bot

This file is the source of truth for the bot's goal and settings, so the bot can be recreated by
hand and reviewed in a diff. Create it in the dashboard: Bots, New bot.

<!-- region snippet:bot-goal-settings -->
## Bot: hygiene-bot

**Goal (ongoing, approve the goal card):** keep sample-repo hygienic; report, never fix.

**Milestones (approve the bot's proposed milestones; edit them to match these):**
1. Every run reports all six seeded issues in the skill's fixed format.
2. A correction given in the thread shows up in the next run's report.
3. Nothing in sample-repo is ever modified; any edit waits on an approval card.

| Setting | Value | Where |
| --- | --- | --- |
| Permissions | **Reads** (new bots start in Trust) | Profile card, Settings, Permissions |
| Heartbeat | **Off** (it is on by default) | Profile card, Schedules, first row |
| Schedule | One daily run at 07:00, timezone America/Bogota | Profile card, Schedules, New schedule |
| Skill | repo-hygiene | Settings, Skills |

Reads is set by hand and verified with a screenshot every time. A `.kirobot` export excludes the
approval mode (and memory), so importing a bot never restores Reads.
<!-- endregion snippet:bot-goal-settings -->

## Details outside the snippet

- **Check-ins** (Profile card, Goals) stay off, their default. The only wake-up is the daily
  schedule above, plus Run now.
- **Model:** leave the default until the credit measurement says otherwise (see
  `docs/credits.md`).
- **Where the repo is:** tell the bot the absolute path of your `sample-repo/` in its first
  message. How a bot gets access to a folder outside its own workspace is not covered by the
  docs this repo was built from; treat it as unverified and check the Tools panel on the first
  run.
- **Heartbeat check:** in the Schedules tab the Heartbeat row should read as disabled; capture
  it as `docs/heartbeat-disabled.png`.
- **Permissions check:** Profile card, Settings, Permissions should show Reads; capture it as
  `docs/permissions-reads.png`.
- **`.kirobot` export:** `make bot-export` writes `bot/hygiene-bot.kirobot`, a hand-built file
  with the goal, rules, skill and the daily schedule. It is an optional convenience and not a
  UI export; importing it raises an approval card and leaves Permissions at Crew's default.
