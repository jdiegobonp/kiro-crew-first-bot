# Outline: Your first Kiro Crew bot on a laptop

- **Run:** run-20261207-01
- **Phase:** 1 (Outline). Waiting on GATE 2.
- **Spec:** `article/spec.yaml` (read-only scope contract)
- **Snippet manifest:** `article/snippets.yaml` (18 snippets)
- **Target length:** about 12 minutes (`estimated_read_time_min: 12` in the spec), roughly 2,600–2,800 words of prose plus code.
- **Audience:** solo developers and small teams who are new to persistent agents. They know git, make, and a terminal. They have no AWS account and no paid Kiro plan.

---

## Title
**Your first Kiro Crew bot on a laptop: a read-only repo-hygiene bot with schedules, memory, and an approval boundary**

## Subtitle
Install open-source Kiro Crew, give one bot a daily job it can read but never write, prove it finds every planted problem, and measure what each run costs on the Free tier.

## Hook (first 3 paragraphs)
1. **Problem.** A persistent agent that wakes on a schedule and remembers what you told it is useful. It is also something you leave running near your code without watching. Most first tutorials skip the two questions that matter: how do you know it found everything, and how do you know it won't change anything?
2. **Approach.** This article builds a bot with a narrow job: keep a sample repo hygienic, report findings, and never fix them. It runs locally in Kiro Crew with Reads approval mode, one daily schedule, and Heartbeat turned off.
3. **Payoff (stated explicitly).** By the end you'll have a bot that runs daily on your laptop and reports all 6 planted issues. A `make verify-report` check proves it found every one. You'll have watched a requested edit held on an approval card while `git status` stays empty, and you'll have a measured per-run credit cost with a fallback plan if 50 Free-tier credits a month aren't enough.

---

## Sections

### Intro (no heading): the problem, the bot, the payoff
Covered by the hook above. It ends with a one-line list of prerequisites (laptop, git, make, Python 3.12+, a free Kiro account, about 25 minutes of setup) and a pointer to the "Get the code" section.

## What you'll build
Show the whole system before any steps: one laptop gateway, one bot, one skill, one schedule, a read-only sample repo, and three output files (report, credits log, run log). *Diagram D1.*

### What this bot will never do
State the non-goals in reader terms: no writes or auto-fix, no pushes or PRs, no Heartbeat, no `--approval-mode auto`, no AWS, and no paid plan. This sets expectations and explains why the scope is narrow.

## Install Kiro Crew and confirm the gateway
Explain that `make setup` wraps the desktop app or one-line installer, then runs `kirocrew setup` and `kirocrew doctor`. Then sign in on the Free tier and open the dashboard at `http://localhost:5476`. **Why:** checking `doctor` and `status` first saves you from debugging a bot when the real problem is the gateway.

## Plant six problems you can count
Show `scripts/seed_issues.py`, which plants 6 deterministic issues (fake AWS key pattern, unpinned dependency, broken relative link, TODO without an issue reference, a file over 1 MB, CRLF endings) and writes `expected-issues.json`. **Why:** you can only check an agent's work against a known answer key, and stable IDs make the check repeatable.

## Teach the checklist: the repo-hygiene skill
Walk through `skills/repo-hygiene/SKILL.md`: the frontmatter (name, description, triggers, always), the checklist, and the fixed report format (one line per finding: issue ID, file, line). Cover both ways to install it (copy into `~/.kiro/crew/skills/` or import from GitHub). **Why:** a fixed format is what makes the report machine-checkable.

## Create the bot: goal, milestones, and Reads
Bots → New bot. Approve the ongoing goal ("keep sample-repo hygienic; report, never fix") and its milestones. Store the goal text and settings in `bot/BOT.md`.

### Switch from Trust to Reads, and verify it by hand
New bots start in Trust. Switch to Reads under Profile → Settings → Permissions. Explain that a `.kirobot` export does not include the approval mode, so you set Reads by hand every time and confirm it with a screenshot. **Why:** the approval boundary is the main safety control here, so it can't depend on an import.

### Leave Heartbeat off
Heartbeat wakes the bot on its own, and each wake uses credits. A single explicit schedule makes it predictable when the bot runs and what it costs.

## Run it daily, and run it now
Create one custom schedule (Profile card → Schedules → New schedule, for example 07:00 with an explicit timezone). Then show the manual path: Run now, or `kirocrew cron trigger <job_id>` if the job shows up in `kirocrew cron list`. **Why:** an explicit timezone prevents surprises after daylight-saving changes or travel, and a manual trigger lets you test without waiting a day.

## Check its work: make verify-report
Save the report as `reports/latest.md` and run `make verify-report`, which exits 0 only when every seeded ID is present. Show a passing run and a failing run with one ID removed. **Why:** "the bot said it's fine" is not a test. An exit code is.

## Memory: a correction that carries into the next run
Give the bot a correction in its thread ("also flag files without a trailing newline"). Find it under Profile card → Profile → Memory or Notes, and show it appear in the next run's report. Briefly tour the Crew log panel (Status, Usage, Timeline, Tools, Approvals) and the session work ledger as the record of what the bot did.

## The approval boundary: ask it to break the rule
Ask the bot to fix the CRLF issue. The edit is held on an approval card, you decline, and `git -C sample-repo status --porcelain` prints nothing. **Why:** don't take the safety claim on trust. Show it, with the evidence (screenshot plus empty `git status`). *Diagram D3.*

## What a run costs on the Free tier
Present the cost as a measurement, not a promise. `make log-credits` appends one row per run to `credits-log.csv`, using credits read from the cron run usage footer, the Goals tab, or Settings → Overview → Usage. `make check-credits-log` checks the row count against `runs.log`.

### The measured numbers
Report the average credits per run, the projected runs per 50-credit month, and the recommended fallback, all taken from `docs/credits.md` at sync. Keep this a placeholder until the tag exists. *(Open question in the spec: no source states a per-run cost or confirms Free-tier sufficiency.)*

### If 50 credits aren't enough: four fallbacks
In order: (a) pin a low-multiplier Free-tier model (Qwen3 Coder Next 0.05x or MiniMax M2.1 0.15x, else Auto 1.0x); (b) run weekly; (c) run only on manual trigger; (d) move the deterministic checks to a zero-token `--command`/`--script` cron job and use the bot only to summarize. **Why:** (d) is the most robust because the checks never needed a model to begin with.

## Sidebar: the Kiro Memory preview is not bot memory
Optional and short. Kiro Memory (read-only preview, Crew 0.13.0+) can be turned on in a personal dashboard chat. It does **not** apply to bot threads, workers, or scheduled runs, so this bot's memory is its own Memory and Notes. No snippet.

## Trade-offs / when not to use this
- A laptop gateway runs only when the laptop is awake. It is not a 24/7 service.
- Reads mode means every fix is manual. That's the point, but it is also friction.
- LLM checks cost credits, while a linter or pre-commit hook is free and deterministic. Use the bot for summarizing and triage, not as a replacement for CI.
- Free-tier rate limits and the 50-credit cap limit how often it can run.
- The approval mode isn't exported, so it is a manual step that people forget.
- If you need team access, SSO, messaging integrations, or anything that writes, this setup is the wrong starting point.

## Clean up
`make clean` removes the schedule (a documented manual step or `kirocrew cron remove <job_id>`) and resets sample-repo with `git checkout -- . && git clean -fd`. **Why:** a forgotten schedule keeps spending credits.

## Get the code
Links to the `v1.0-article` tag and the README, plus the tested Kiro Crew version recorded there. *(Links filled in at sync.)*

---

## Key diagrams and visuals
- **D1: Architecture (What you'll build).** The laptop box contains the Kiro Crew gateway (:5476), the dashboard, the bot (Reads, Heartbeat off), the repo-hygiene skill, and the daily schedule. The bot has a read-only arrow to `sample-repo/` and a dashed "needs approval" arrow for writes. Outputs: `reports/latest.md` → `make verify-report` ← `expected-issues.json`, and run usage → `credits-log.csv` ↔ `runs.log`.
- **D2: One run, end to end (Run it daily, and run it now).** Sequence: schedule or Run now → bot → loads the skill → reads sample-repo → writes the report → reader saves `reports/latest.md` → `make verify-report` → `make log-credits`.
- **D3: The approval boundary (The approval boundary section).** Flow: "fix CRLF" request → Reads mode → write intercepted → approval card → Decline → `git status --porcelain` is empty.
- **Screenshots (from `docs/`, per acceptance criteria):** Permissions set to Reads, Heartbeat disabled under Schedules, the approval card, a schedule row with an explicit timezone, and a run usage footer (elapsed time, credits, model).

## Notes for Scaffold and Orchestrator
- **Fact check (official docs, read 2026-12-07):** per https://kiro.dev/docs/crew/capabilities/skills/, `triggers` take effect only when `skills.max_triggered` is greater than 0 (the default is 0). By default, skills load on demand by `name` and `description`, and GitHub import uses the `owner/repo:path` form for **public** repos. So the skill section should stress a clear name and description and not imply that triggers fire by default. Per https://kiro.dev/docs/crew/bots/manage-bots/, new bots start in Trust, Reads "allows reads without approval; asks before other changes except specified built-in operations", and custom schedules are created under Profile card → Schedules → New schedule. Both are consistent with the spec.
- Every factual claim about Kiro or AWS in the draft must trace to `spec.yaml` → `sources`. The spec marks some items unverified, and the draft must not state them as facts. See the flags in the hand-off.
