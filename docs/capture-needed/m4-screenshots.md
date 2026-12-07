# PLACEHOLDER: NOT A CAPTURE (m4-bot-setup) - blocked: scope

Two screenshots need a signed-in Kiro Crew with a real bot. They were not produced in this
build because the build environment has no Kiro account, and nothing here is faked.

| Save as | What it must show |
| --- | --- |
| `docs/permissions-reads.png` | Bot Profile card, Settings, Permissions with **Reads** selected |
| `docs/heartbeat-disabled.png` | Bot Profile card, Schedules tab with **Heartbeat** disabled |

Commands to get there:

```bash
make setup && kirocrew gateway        # terminal 1
kirocrew token                        # prints the dashboard URL with an access token
# In the dashboard: Bots > New bot (follow bot/BOT.md), then capture both screens.
make check-captures                   # exits 0 once every capture exists
```

Delete this file's row from `scripts/check_captures.py` only by adding the real screenshots.
Do not include account names, emails or tokens in the screenshots.
