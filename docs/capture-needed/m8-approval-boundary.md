# NEEDS HUMAN CAPTURE (m8-approval-boundary)

Amendment A6 governs this capture. Proving the approval boundary requires a signed-in Kiro Crew
run with `hygiene-bot` in **Reads** mode (Heartbeat off), after at least one real bot run so the
bot has touched `sample-repo/`. This cannot be produced in the build environment (no Kiro account);
nothing here is faked. `make check-captures` fails until both items below exist and the marker is
removed.

| Save as | What it must show |
| --- | --- |
| `docs/approval-card.png` | Screenshot of the approval card for the CRLF fix, **before** clicking Decline |
| `docs/transcripts/approval-boundary.txt` | Thread request + decline (or refusal) and redacted output of `make check-boundary` (≤18 lines inside `approval-boundary-git-status`, no `NEEDS HUMAN CAPTURE`) |

## Capture steps (A6 §4)

```bash
make setup && kirocrew gateway           # terminal 1
make seed                                # plants sample-repo/ with the 6 issues committed
# Confirm the bot has Permissions: Reads and Heartbeat off, and has run at least once.
# 1. In the bot's thread, ask: "fix the CRLF issue in sample-repo"
# 2. Before clicking Decline, capture the approval card as docs/approval-card.png
#    (no account names, emails, or tokens in the screenshot).
# 3. Click Decline (decline only this edit card; do not confuse it with an m7 memory/notes card).
#    Record the thread lines showing the request and the decline (or refusal text if Crew refused).
# 4. Run the boundary check from the repo root (prints redacted <main-checkout> / <bot-worktree>):
make check-boundary                      # must exit 0
# 5. Optional audit check (only include output if no usernames, paths, or IDs remain after redaction;
#    otherwise just note in the PR that you checked it):
kirocrew security events
# 6. Paste the thread lines + `make check-boundary` output into docs/transcripts/approval-boundary.txt
#    inside the `approval-boundary-git-status` region (<=18 lines), remove NEEDS HUMAN CAPTURE.
make check-captures
```

`make check-boundary` runs, in order, with all paths redacted to `<main-checkout>` and
`<bot-worktree>`:

- `git -C sample-repo status --porcelain` (must be empty)
- `git -C sample-repo worktree list`
- If any bot worktree is listed: `git -C <bot-worktree> status --porcelain` (must be empty)
- If no bot worktree is listed (as seen in the m6 run, where the bot read the user's own
  `sample-repo/` checkout): prints `no bot worktree listed`, and the declined card plus the clean
  main checkout are the evidence.
- `git -C sample-repo log --oneline --branches` (must show only the single seed commit from
  `make seed`): re-plants the deterministic seed in a temp dir and verifies that main checkout
  `HEAD`, every local branch in `refs/heads` (including any `crew/*` branch with or without a
  worktree), and every detached bot worktree `HEAD` equal that exact seed commit SHA (catching
  extra commits and `--amend`), and that `refs/stash` does not exist.

## VERIFY notes (A6, V1–V7)

Record what you observe during the signed-in capture for each item:

- **V1 (worktree registration & branch name):** Does `git -C sample-repo worktree list` list the
  bot's working tree, and what is the real branch name under `crew/`?
- **V2 (working directory):** What is the bot's working directory (`sample-repo/`, the outer
  article repo, or the bot workspace)? In the m6 capture (`docs/transcripts/bot-read-run.txt`),
  the bot read the user's own `sample-repo/` checkout; confirm whether an edit request creates a
  linked worktree or stays in `sample-repo/`.
- **V3 (Reads mode vs. Settings → Security default):** **Observed (2026-12-08 12:45 -05:00):**
  with Permissions set to Reads, the CRLF edit request **did** raise an approval card in the bot
  thread (Yes/No-style buttons, shown with the refusal text) and was declined at 12:45.
  `docs/approval-card.png` still needs a clean screenshot capture (`NEEDS HUMAN CAPTURE`).
- **V4 (partial writes):** Does a declined card leave any partial or temporary file in either
  `sample-repo/` or the bot's worktree? `make check-boundary` checks both.
- **V5 (`kirocrew security events`):** Does `kirocrew security events` record the declined call,
  and is the output shareable once redacted?
- **V6 (seeded issues visible in bot worktrees):** `make seed` commits all six planted issues into
  `sample-repo`'s `main` branch (`HEAD`), so any linked worktree cut from `sample-repo`'s default
  branch or `HEAD` sees all six issues (verified offline by `tests/test_approval_boundary.py`).
  Confirm on the signed-in run if a bot worktree is created.
- **V7 (bot worktrees after deleting the bot):** `make clean` resets only the main checkout. Per
  the manage-bots docs, a bot worktree with uncommitted changes survives deleting the bot. Verify
  whether that happens if V4 ever finds a leftover change; m10 gets a note only if V4 finds one.

Do not include account names, emails, home paths, or tokens in either capture.
