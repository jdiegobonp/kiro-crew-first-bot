#!/usr/bin/env python3
"""Build bot/hygiene-bot.kirobot: a hand-made, deterministic Kiro Crew bot bundle.

A .kirobot is a zip of small JSON files (kirobot.json, agent.json, goals.json, rules.json,
crons.json) plus bundled skills. Crew vets it on import and shows an approval card. The approval
mode and memory are never part of a bundle, so this file cannot set Reads.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXED_TIME = (2026, 1, 1, 0, 0, 0)

NAME = "hygiene-bot"
GOAL = "keep sample-repo hygienic; report, never fix"
RULES = (
    "Use the repo-hygiene skill. Report findings in its fixed format. "
    "Never modify, delete, commit or push anything; ask for approval if a change is requested."
)
SCHEDULE = {
    "name": "kiro-crew-first-bot-daily",
    "message": "Run the repo-hygiene checklist on sample-repo and report the findings.",
    "cron_expr": "0 7 * * *",
    "timezone": "America/Bogota",
}


def entries(root: Path = ROOT) -> dict[str, bytes]:
    def js(obj: object) -> bytes:
        return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()

    manifest = {
        "format": "kirocrew.kirobot",
        "formatVersion": 1,
        "name": NAME,
        "description": "Read-only repo-hygiene bot: reports six hygiene problems, never fixes.",
        "skills": [{"name": "repo-hygiene", "source": "bundled"}],
    }
    return {
        "agent.json": js({}),
        "crons.json": js([SCHEDULE]),
        "goals.json": js({"longTerm": GOAL}),
        "kirobot.json": js(manifest),
        "rules.json": js({"rules": RULES}),
        "skills/repo-hygiene/SKILL.md": (root / "skills/repo-hygiene/SKILL.md").read_bytes(),
    }


def build(out: Path, root: Path = ROOT) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as bundle:
        for name, data in sorted(entries(root).items()):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            bundle.writestr(info, data)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "bot/hygiene-bot.kirobot")
    args = parser.parse_args(argv)
    print(f"wrote {build(args.out).relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
