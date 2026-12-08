# m7-memory capture notes (captured)

`docs/transcripts/memory-correction.txt` holds the real 2026-12-08 (-05:00) capture and clears
the `m7-memory` row in `make check-captures`. A `Memory > Lessons` screenshot is optional extra
evidence, not a blocker.

## Observed on 2026-12-08 (-05:00)

- **12:58 correction** via `kirocrew chat --headless --agent hygiene-bot` (`0.219` cr, `10.6s`,
  `asks 0`): the bot called `learn_add` and replied `"Lesson saved: In all hygiene runs, include
  a check HYG-007: flag any file that is missing a trailing newline. This check comes after the
  six checks defined in skills/repo-hygiene/SKILL.md."` No approval card appeared for the lesson
  write.
- **12:59 aborted headless scan:** stopped at the first read approval (`find`), exit `3`,
  `0.2165` cr (did not use `--approval-mode trust`, which would auto-approve writes).
- **13:00 dashboard thread run -> 13:01 report:** the lesson was applied when the 13:00 prompt
  asked to apply saved lessons (unprompted recall not tested). The bot reported `HYG-001..006`
  (`6/6`, `make verify-report` exit 0; `make check-boundary` exit 0) and `"HYG-007 fired on
  nothing — all files end with a newline"`.
- **Why HYG-007 missed `data/export.csv`:** in the seeded `sample-repo/`, `data/export.csv` lacks
  a trailing newline (last byte `0x31`), so the expected `HYG-007` finding is `data/export.csv:1`.
  The bot's scanner used `continue` after `HYG-005` (>1 MB) and skipped the remaining checks for
  that file. `skills/repo-hygiene/SKILL.md` and `scripts/hygiene_checks.py` now forbid
  short-circuiting on `HYG-005`.

## Reference report (repo-side checker)

What a report with `HYG-007` firing looks like (output of `scripts/hygiene_checks.py --trailing-newline sample-repo`, reference only):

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
check added later. `HYG-007` stays out of `expected-issues.json`, and `make verify-report` stays
at `6/6`.
