# m4-bot-setup screenshots: captured

Both screenshots were captured by hand on a signed-in Kiro Crew with a real bot and are committed
unmodified. `make check-captures` no longer lists them. This file stays because
`scripts/check_captures.py` names it as the guide for these two rows: if either image is deleted,
the check fails again and points here.

| Saved as | What it shows | Status |
| --- | --- | --- |
| `docs/permissions-reads.png` (554x132) | Bot Profile card, Settings, Permissions: **Reads** | done |
| `docs/heartbeat-disabled.png` (551x679) | Bot Profile card, Schedules tab: **Heartbeat** toggled off | done |

To redo a capture:

```bash
make setup && kirocrew gateway        # terminal 1
kirocrew token                        # prints the dashboard URL with an access token
# In the dashboard: Bots > New bot (follow bot/BOT.md), then capture both screens.
make check-captures                   # lists a screenshot until its file exists
```

Do not include account names, emails or tokens in the screenshots.
