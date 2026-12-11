# kiro-crew-first-bot

A runnable companion repo for the article **"Your first Kiro Crew bot on a laptop: a read-only
repo-hygiene bot with schedules, memory, and an approval boundary"**.

> Companion repo for the article [Your first Kiro Crew bot: read-only, scheduled, and measured](https://medium.com/p/f5903852221b) on Medium.

You install open-source [Kiro Crew](https://github.com/kirodotdev/KiroCrew) locally, plant six
known hygiene problems in a sample repo, and give one bot a daily, read-only job: report them,
never fix them. Later milestones add the skill, bot settings, schedule, report check, memory and
approval-boundary evidence, and a credit measurement. The repo holds code, tests, CI, docs and
captured transcripts only.

This repo is built in milestones, one pull request each:

| Milestone | What it adds | Status |
| --- | --- | --- |
| m1-install | `make setup`, gateway check, CI | done |
| m2-sample-repo | `sample-repo/`, `make seed`, `expected-issues.json` | done |
| m3-skill | `skills/repo-hygiene/SKILL.md` | done |
| m4-bot-setup | `bot/BOT.md`, Reads and Heartbeat evidence | done |
| m5-schedule | daily schedule and manual trigger | done |
| m6-verify | `make verify-report` | done |
| m7-memory | memory-correction transcript | done |
| m8-approval-boundary | `make check-boundary`, approval-boundary transcript (A6) | this PR (card and transcript need human capture) |
| m9-credits | `make log-credits`, `docs/credits.md` | done (measurements need human capture) |
| m10-cleanup | `make clean`, `scripts/remove_schedule.py` | done |

## Prerequisites

- macOS, Windows, or Linux laptop (Linux: the desktop app needs glibc 2.34+; the one-line
  installer used by `make setup` works on older systems and provisions its own CPython 3.12).
- `git`, `make`, `curl`, `bash`, and Python 3.12+.
- A free Kiro account (Free tier: $0, 50 credits/month). Sign-in is interactive and is not
  scripted by this repo.
- Roughly 2 GB of free disk for Crew, its venv, and the embedding model (estimate, unverified).

## Tested version

Kiro Crew **0.14.3** (stable channel, released 2026-12-07), minimum supported **0.14.2**.
`make setup` was verified on **Ubuntu 24.04 (x86_64)**: the pinned install took about 30 seconds.
It was also verified on **macOS (Apple Silicon, Homebrew)**: after `make setup` and a Kiro sign-in
through KAS (social/Google login), `kirocrew doctor` exited 0 and showed the dashboard on port
5476, `kirocrew status` showed the version and uptime, and `make check-gateway` reported the
gateway on port 5476 (see `docs/transcripts/doctor-status.txt`). **Windows is untested.**
If the desktop app does not put `kirocrew` on your `PATH` (the Crew docs do not say),
`make setup` will not see the app's copy and will install the wheel next to it. Put the app's CLI
on `PATH` first, or skip `make setup` and run `kirocrew doctor` yourself, to avoid two copies.

## Setup

```bash
make setup          # install or validate Kiro Crew >= 0.14.2, then setup + doctor
kirocrew gateway    # start the gateway in this terminal (dashboard: http://localhost:5476)
```

Then sign in to Kiro on the Free tier from the dashboard (Settings, Kiro account) or with
`kirocrew kas login`, and confirm the gateway:

```bash
make check-gateway  # doctor, status, and a check that the dashboard answers on port 5476
```

What each piece tells you: `kirocrew doctor` exits 0 and shows the dashboard URL
(`http://localhost:5476`); `kirocrew status` confirms the gateway is up (version and uptime; it
does not print a port); and `make check-gateway` confirms the port really answers.

Notes:

- `make setup` runs `kirocrew setup --agent-only`. A plain `kirocrew setup` opens an interactive
  wizard (workspace folder, timezone, dashboard URL) that cannot run unattended; run it yourself
  if you want to change those defaults.
- If Kiro Crew is already installed through the desktop app, `make setup` validates the version
  and does not reinstall. If it is missing or older than the minimum, it runs the official
  installer, pinned to the tested version (the installer verifies a signed manifest).
- The installer puts `kirocrew` in `~/.local/bin`; `make` adds that to its own `PATH`, but add it
  to your shell `PATH` to run `kirocrew` directly.
- If `kirocrew --version` is found but fails or prints nothing readable, `make setup` stops with
  an error instead of reinstalling over it.
- The dashboard port defaults to 5476. `make check-gateway` follows `KIROCREW_PORT` if it is set
  in your environment (Crew reads the same variable). `make` does not load `.env`, so
  `.env.example` only documents the variable: `export KIROCREW_PORT=5477` yourself.

## Plant the six problems

```bash
make seed           # (re)creates sample-repo/ and writes expected-issues.json
```

`make seed` builds `sample-repo/` as its own small git repository, with the planted state
committed, so `git -C sample-repo status --porcelain` is empty until something edits it. It plants
exactly six problems with stable IDs and records `{id, file, line}` for each in
`expected-issues.json` (the answer key). Running it twice gives byte-identical output.

| ID | Problem | File |
| --- | --- | --- |
| HYG-001 | fake AWS key pattern (`AKIAIOSFODNN7EXAMPLE`, AWS's documented example) | `config/settings.env` |
| HYG-002 | unpinned dependency | `requirements.txt` |
| HYG-003 | broken relative Markdown link | `README.md` |
| HYG-004 | TODO without an issue reference | `src/app.py` |
| HYG-005 | file over 1 MB | `data/export.csv` |
| HYG-006 | CRLF line endings | `scripts/build.sh` |

`scripts/hygiene_checks.py` is a plain-Python reference checker for the same six checks. The tests
use it as an independent oracle, and it is the zero-token fallback described later. `sample-repo/`
and `expected-issues.json` are generated and gitignored.

## Install the skill

`skills/repo-hygiene/SKILL.md` is a Kiro Crew skill (frontmatter: `name`, `description`,
`triggers`, `always`). It holds the six-item checklist, a "report, never fix" rule, and the fixed
report format: one line per finding, `<issue-id>  <file>:<line>`.

```bash
# region snippet:skill-install-commands
# Option 1: copy the skill into Crew's skills folder (same as: make install-skill)
mkdir -p ~/.kiro/crew/skills && cp -r skills/repo-hygiene ~/.kiro/crew/skills/
# Option 2: Settings > Skills > Discover, then import (the repo must be public):
#   jdiegobonp/kiro-crew-first-bot:skills/repo-hygiene
# endregion snippet:skill-install-commands
```

By default `skills.max_triggered` is 0, so `triggers` do not inject the skill by themselves.
Crew gives the agent an index of skills by name and description, so those two fields are what
make the skill discoverable. A GitHub import is a snapshot pinned to the commit it resolved:
re-import to pick up changes.

## Create the bot

Follow `bot/BOT.md`: Bots, New bot; approve the goal ("keep sample-repo hygienic; report, never
fix") and the milestones, **unticking the Heartbeat checkbox on the goal card before you approve it**
(Heartbeat is off by default, but that checkbox starts ticked and each wake costs credits); then set
**Permissions to Reads** (new bots start in Trust). Reads is a manual step you verify every time: a `.kirobot` export does not
include the approval mode. `make bot-export` builds an optional hand-made bundle
(`bot/hygiene-bot.kirobot`); importing it raises an approval card and does not set Reads.

Two screenshots prove the settings, both captured from a real signed-in bot:
`docs/permissions-reads.png` (Settings, Permissions: Reads) and `docs/heartbeat-disabled.png`
(Schedules tab, Heartbeat off). The Schedules tab also shows a "Watching its tasks" row (Running,
wakes when a task reports back or every 5 min). It is a built-in watcher for the bot's own open
tasks, separate from Heartbeat and from your schedules. Whether its checks spend credits is
unverified (see the idle-hour measurement in `docs/credits.md`).

`make check-captures` also gates the release on a signed-in run that shows the bot reading
`sample-repo/` and reporting all six IDs (`docs/transcripts/bot-read-run.txt`). The docs say Reads
allows reads without approval and that the bot's own Git working tree is not a permission boundary.
In the m6 run the bot read the user's own checkout (`sample-repo/` in the repo) and reported 6/6; see
`docs/transcripts/bot-read-run.txt`.

## Schedule it daily, and run it now

**Prerequisite:** run `make install-skill` before creating the schedule so `repo-hygiene` is in
Crew's installed skill set.

In the dashboard open the bot's Profile card, Schedules, New schedule. Give it a name
(`kiro-crew-first-bot-daily`), a time of **07:00**, an explicit timezone of **America/Bogota**, and
this prompt (replace `<abs-path>` with the absolute path to your repo, never a relative path):

> Load and follow skills/repo-hygiene/SKILL.md. Run the repo-hygiene checklist on `<abs-path>/sample-repo` and report the findings.

In the real 12:29 run (triggered by hand, `docs/run-usage-footer.png`; report text noted in
`docs/capture-needed/m5-schedule.md`), `make install-skill` had not been run yet (it was first run
at 12:33), so the bot reported "The skill is not in the installed set" and had to search for it;
the 6/6 result came from the explicit prompt. Keeping `Load and follow skills/repo-hygiene/SKILL.md`
in the prompt is belt-and-braces — the installed skill + prompt combination is not yet tested on a
run. Confirm the selected agent is your bot. An explicit zone means "07:00 America/Bogota" stays
the same moment through daylight-saving changes and travel; a schedule tied to the machine's clock
does not. Capture the schedule row as `docs/schedule-row.png` (it needs a signed-in Crew).

**macOS note (portable CRLF checks):** macOS ships BSD `grep` 2.6.0, which does not support `-P`.
In the 12:53 run, the bot ran `find ... | xargs grep -lP '\r' 2>/dev/null`; BSD `grep` rejected
`-P`, and dropping stderr turned that failure into a silent false negative (`HYG-006`: "no CRLF
found", even though `grep -c $'\r' scripts/build.sh` returns `2`). `skills/repo-hygiene/SKILL.md`
now requires portable `grep -c $'\r'` or `file` (never `-P`), forbids sending stderr to
`/dev/null`, and requires reporting failed check commands as check errors.

Do not wait a day to test it. **Run now** on the Schedule page fires it immediately, and the run
row shows a usage footer with elapsed time, credits and model (`docs/run-usage-footer.png` shows
the real 12:29 run triggered by hand: `auto · 1.02 credits · 1m 4s`, all six findings; Kiro titles
every schedule run `Cron Job Result`, even when started by hand — see `docs/credits.md`). From a
terminal, if the bot's schedule is listed:

```bash
# region snippet:schedule-manual-trigger
kirocrew cron list                 # find the bot's job id, if its schedule is listed
kirocrew cron trigger <job_id>     # fire it now
# Not listed? Use Run now on the bot's Schedule page instead.
# Never add --approval-mode auto: it would skip the approval boundary.
# endregion snippet:schedule-manual-trigger
```

Notes from real runs:

- Recreating a schedule assigns a new `<job_id>`, so re-run `kirocrew cron list` before triggering.
- `kirocrew cron trigger <job_id>` returns `409` while a run is already **Waiting** in its start
  window.
- `kirocrew cron list` also shows goal-created `Weekly report` and `Monthly review` jobs alongside
  your own schedule.

`kirocrew cron history <job_id>` lists past runs. Nothing in this repo uses `--approval-mode auto`
(a test enforces it), and the Heartbeat stays off. The daily schedule and Run now are the wake-ups
you control; the bot's built-in "Watching its tasks" watcher also wakes it when a task reports back
or every 5 minutes, and whether those idle wakes cost credits is unverified.

## Check its work: `make verify-report`

After a run, save the bot's report as `reports/latest.md` and check it against the answer key:

```bash
make verify-report                       # reads reports/latest.md and expected-issues.json
make verify-report REPORT=other.md       # check another file
```

It prints `6/6 issues reported` and exits 0 only when every issue in `expected-issues.json` appears
as a finding line (`<issue-id>  <file>:<line>`, optionally behind a Markdown bullet or backticks)
with the key's ID, file **and** line. Otherwise it prints `missing: <ids>` (ID absent) or
`wrong location: <id> (expected <file>:<line>)` and exits 1 (make reports that as `Error 1`).
Findings beyond the key, such as a check you added later, are ignored: they never make the check
pass or fail. Exit 2 means a file is unusable (no report saved, or `make seed` not run).

**How `reports/latest.md` is produced:** you save it by hand, by copying the report lines from the
bot's thread (or its Run now result). The bot is in Reads mode, which asks before changes, and
this repo never asks it to write files. Keep `reports/latest.md` for the bot's report only.

**Release evidence.** The proof that the bot reads `sample-repo/` and finds all six issues is
`docs/transcripts/bot-read-run.txt`, the capture that `make check-captures` gates on. Paste the
bot's report there and run `make verify-report REPORT=docs/transcripts/bot-read-run.txt`; it must
print `6/6 issues reported`. `docs/transcripts/verify-report.txt` holds those two runs (a pass and
one with an ID removed) and is a marked placeholder until a human captures them.

**Grader self-test, not bot evidence.** `python3 scripts/hygiene_checks.py sample-repo` prints the
reference answer. Saving that as a report makes `make verify-report` pass with no bot involved, so
it shows only that the grader works. The tests do this on every run.

## Memory: saving a lesson and applying it when asked

In the bot's thread, give it a correction:

> also flag files without a trailing newline

If an approval card appears for the bot's memory or notes, **approve it**: it changes the bot's own
memory, not `sample-repo/`, and declining it loses the correction (the next run would not show the
new check). In the 2026-12-08 capture, the correction was sent with
`kirocrew chat --headless --agent hygiene-bot` and the lesson write raised no approval card;
whether an in-thread correction under Reads raises one is still untested. The lesson was applied
when the `13:00` prompt asked to apply saved lessons (unprompted recall not tested).
Then open the bot's Profile card, Profile, Memory (or Notes) to confirm the correction is recorded,
and run the bot again with a prompt that asks it to apply saved lessons. The next report should
hold the six original findings **plus** the new check.
In the seeded `sample-repo/` exactly one file lacks a trailing newline (`data/export.csv`, last
byte `0x31`), so `HYG-007  data/export.csv:1` is the expected result of the m7 correction.
`scripts/hygiene_checks.py --trailing-newline sample-repo` prints what a correct report contains
(`HYG-007  data/export.csv:1`); it is a reference, not the bot. `make verify-report` still passes
at `6/6`, because `HYG-007` stays out of `expected-issues.json` and extra findings are ignored.

In the 2026-12-08 m7 capture (`docs/transcripts/memory-correction.txt`), the `12:58` correction
via `kirocrew chat --headless --agent hygiene-bot` saved the `HYG-007` lesson with no approval card,
and the lesson was applied when the `13:00` prompt asked to apply saved lessons (unprompted recall
not tested). The `13:01` report produced `HYG-001..006` (6/6) plus `"HYG-007 fired on nothing — all
files end with a newline"` because the bot's scanner used `continue` after `HYG-005` (>1 MB) and
skipped all remaining checks for `data/export.csv` (last byte `0x31`). `skills/repo-hygiene/SKILL.md`
and `scripts/hygiene_checks.py` now require running every check on every file without
short-circuiting on `HYG-005`. Note: in the `12:59` headless scan, a tool approval ended
`kirocrew chat --headless` with exit `3` (`asked`: the run stopped on any request for a person —
approvals or questions — here a tool approval at the first `find`; `EXIT_ASKED = 3` in
[KiroCrew `cli_chat_headless.py` (`v0.14.3`)](https://github.com/kirodotdev/KiroCrew/blob/1001019f64cf47fe08b8f0e26d20223196ecabe6/src/kiro_crew/cli_chat_headless.py#L41-L65),
where `EXIT_NO_GATEWAY = 8`; note that the public
[kiro.dev CLI Reference](https://kiro.dev/docs/crew/interfaces/cli-reference/#exit-codes) lists
exit `3` as `"Gateway not running (for CLI commands that need it)"`) — never use trust mode
(`--approval-mode trust`) as a workaround, because it would auto-approve writes. That transcript
clears `m7-memory` in `make check-captures` (`docs/capture-needed/m7-memory.md`); a
`Memory > Lessons` screenshot is optional extra evidence, not a blocker.
Kiro Memory (the read-only preview in the personal dashboard) is a different feature and does not
apply to bot threads, workers or scheduled runs: the bot's own Memory and Notes are what carry the
correction.

## Approval boundary: ask it to break the rule

In **Reads** mode, reading is free, but editing a file raises an approval card (or a refusal).
Ask the bot to fix the CRLF issue in `sample-repo`, capture the card as `docs/approval-card.png`
before clicking **Decline**, and decline only that edit card (not an m7 memory/notes card).

Per the Kiro Crew docs (0.12.0+), a bot working in a Git repository may get its own linked Git
working tree and branch under `crew/` (neither memory isolation nor a separate working tree is a
filesystem permission boundary — Reads mode is). Checking only `sample-repo/` is not enough if a
bot worktree exists, so run:

```bash
make check-boundary
```

`make check-boundary` (`scripts/check_boundary.py`) checks `git -C sample-repo status --porcelain`,
lists worktrees with `git -C sample-repo worktree list`, checks `git status --porcelain` for every
linked bot worktree, and re-plants the deterministic seed in a temp dir to verify that main
checkout `HEAD`, every local branch in `refs/heads` (including `crew/*` branches with or without a
worktree), and every detached bot worktree `HEAD` equal that exact seed commit SHA (catching both
extra commits and `--amend`), and that no `refs/stash` exists, printing
`git -C sample-repo log --oneline --branches` (only the single seed line when clean). If no bot
worktree is listed (in the m6 run the bot read the user's own `sample-repo/` checkout), it prints
`no bot worktree listed`. All paths are redacted to `<main-checkout>` and `<bot-worktree>` (no
usernames or home paths).

Both `docs/approval-card.png` and `docs/transcripts/approval-boundary.txt` need a signed-in run,
so they are tracked by `make check-captures` (`docs/capture-needed/m8-approval-boundary.md`, which
also lists the optional `kirocrew security events` audit step).

**Open VERIFY notes (A6, V1–V7):**

- **V1 / V2:** Whether an edit request creates a linked worktree under `crew/` in `sample-repo`
  (or uses `sample-repo/` directly, as the m6 read run did) is verified by the capture.
- **V3 / V4 / V5:** How Reads mode interacts with the default Settings → Security tool approval,
  whether a declined card leaves any temp file, and whether `kirocrew security events` logs the
  declined call in shareable form are verified during the signed-in capture.
- **V6:** `make seed` commits all six planted issues into `sample-repo`'s `HEAD`, so any worktree
  cut from `sample-repo` sees all six issues (tested offline; confirm in the signed-in run if a
  worktree is created).
- **V7 (bot worktrees after deleting the bot):** `make clean` resets only the main checkout. Per
  the manage-bots docs, a bot worktree with uncommitted changes survives deleting the bot. Verify
  whether that happens if V4 ever finds a leftover change; m10 gets a note only if V4 finds one.

## Test

```bash
make venv           # .venv with pinned dev tools (pytest, ruff, bandit, pip-audit)
make lint
make test           # offline: no Kiro account, no network
make security       # bandit + pip-audit
```

CI (`.github/workflows/ci.yml`) runs the same three targets. This repo has no infrastructure as
code, so there is no IaC validation job.

## Cost

Kiro Free is $0 and has 50 credits per month. Installing and running the gateway does not call a
model. Bot runs do. No source says what one bot run costs or whether 50 credits cover a daily bot,
so this repo measures it and does not guess:

```bash
make log-credits CREDITS=<number> MODEL=<model> TRIGGER=manual  # one row per run; TRIGGER=scheduled too
make check-credits-log                                         # rows match runs.log, every value set
python3 scripts/log_credits.py --summary                       # average and runs per 50-credit month
```

Read the credits from the run's usage footer, the bot's Goals tab, or Settings > Overview > Usage
(`SOURCE=usage-footer|goals-tab|settings-usage`). `make log-credits` appends one row to
`credits-log.csv` and one line to `runs.log`, and rejects an empty or non-numeric credits value.
`docs/credits.md` has the four fallbacks if 50 credits are not enough, including a zero-token
`cron add --command` job (America/Bogota) that keeps the checks out of the model. The measured
numbers there are a marked placeholder until a human logs at least three runs on a signed-in Free
account (`docs/capture-needed/m9-credits.md`); `make check-captures` tracks both files.
Nothing in this repo uses AWS.

## Cleanup

```bash
make clean      # remove the schedule, reset sample-repo, delete the seeded files
kirocrew stop   # stop the gateway
```

`make clean` runs from any directory, and from a path that contains spaces (it anchors every path
to the Makefile's own directory). It is one `&&` chain, so a refusing guard stops everything after it,
even under `make -i`. It does four things, in this order:

1. **Guard.** `scripts/clean_guard.py` checks before anything is touched, because the last step
   deletes `sample-repo/` for good. It refuses (exit 1, nothing changed) unless `sample-repo/` is
   absent or is the repo `make seed` made: a real directory with its own `.git/` (a symlink, a plain
   folder or your own cloned repo is refused), whose `HEAD` history is exactly one commit, by
   `seed@example.invalid`, with the message `seed: sample repo with six planted hygiene issues`.
   It also refuses when `git -C sample-repo worktree list` shows any worktree besides
   `sample-repo` itself, because deleting the repo would destroy that worktree and its branch. This
   covers git worktrees only: whether Crew creates a bot's own working tree as one is unverified.
   It refuses too if `sample-repo` has any local branch besides the one HEAD is on, or any git stash,
   because both live only in `.git/` and would be destroyed. If it refuses, move or delete the
   folder yourself, or remove the extra worktrees, branches or stash first.
2. **Schedule.** `scripts/remove_schedule.py` reads `kirocrew cron list`, prints what it will
   remove, and runs `kirocrew cron remove <id>` for each job whose name is exactly
   `kiro-crew-first-bot-daily` (the name this README gives the bot's schedule) or
   `kiro-crew-first-bot-hygiene-checks` (the zero-token job in `docs/credits.md`). Other jobs are
   left alone. It then **always prints the manual step**, even after a successful remove: open the
   dashboard, Bots, your bot, Profile card, Schedules, and delete `kiro-crew-first-bot-daily`.
   Whether a schedule created in the dashboard appears in `kirocrew cron list` is unverified; if
   `make clean` does not say `removed schedule kiro-crew-first-bot-daily`, delete it in the
   dashboard, because a schedule left behind keeps spending credits. If `cron remove` itself
   fails, the command exits 1 so you notice.
3. **Reset.** `git -C sample-repo checkout -- .` and `git -C sample-repo clean -fd` undo anything
   edited or added in the sample repo's own working tree. The seeded issues are committed in that
   repo, so this alone does not remove them; step 4 does.
4. **Delete.** `rm -rf sample-repo expected-issues.json`. Run `make seed` for a fresh copy.

`make clean` does not delete the bot, its memory, or your reports: `reports/latest.md`,
`credits-log.csv`, `runs.log` and `docs/` stay. Deleting the bot is a dashboard action and, per the
Kiro docs, keeps its workspace, memory and transcripts, so review or remove those there. A bot in a
Git repository also gets its own working tree and branch per the docs; `make clean` neither resets
nor deletes that tree unless it is a registered worktree of `sample-repo`, in which case the guard
refuses (the approval-boundary milestone looks at this and is on hold). In the m6 capture the bot
read your own `sample-repo/` checkout, not a separate tree.

Stop the gateway with `kirocrew stop` (or Ctrl-C if you ran it in the foreground). If you use the
desktop app, quit the app instead: `kirocrew stop` refuses while the app supervises the gateway,
because the app would start it again.

## License

MIT. See [LICENSE](LICENSE).
