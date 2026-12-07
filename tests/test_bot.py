import json
import subprocess
import zipfile
from pathlib import Path

import build_kirobot
import check_captures
import pytest

ROOT = Path(__file__).resolve().parent.parent
BOT_MD = " ".join((ROOT / "bot/BOT.md").read_text(encoding="utf-8").split())
KIROBOT = ROOT / "bot/hygiene-bot.kirobot"


def test_bot_md_records_goal_and_required_settings():
    assert "keep sample-repo hygienic; report, never fix" in BOT_MD
    assert "**Reads**" in BOT_MD
    assert "**Off**" in BOT_MD
    assert "07:00" in BOT_MD
    assert "America/Bogota" in BOT_MD
    assert "excludes the approval mode" in BOT_MD


def test_bot_md_never_recommends_trust_or_auto():
    assert "Trust" in BOT_MD  # only as the default to switch away from
    assert "--approval-mode auto" not in BOT_MD


def test_kirobot_build_is_deterministic_and_committed_copy_is_current(tmp_path):
    first = build_kirobot.build(tmp_path / "a.kirobot")
    second = build_kirobot.build(tmp_path / "b.kirobot")
    assert first.read_bytes() == second.read_bytes()
    assert KIROBOT.read_bytes() == first.read_bytes(), "run `make bot-export` and commit"


def test_kirobot_has_goal_rules_skill_and_bogota_schedule():
    with zipfile.ZipFile(KIROBOT) as bundle:
        names = set(bundle.namelist())
        assert {"kirobot.json", "agent.json", "goals.json", "rules.json", "crons.json"} <= names
        assert "skills/repo-hygiene/SKILL.md" in names
        goals = json.loads(bundle.read("goals.json"))
        crons = json.loads(bundle.read("crons.json"))
    assert goals["longTerm"] == "keep sample-repo hygienic; report, never fix"
    assert [c["timezone"] for c in crons] == ["America/Bogota"]
    assert crons[0]["cron_expr"] == "0 7 * * *"


def _keys(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield key.lower()
            yield from _keys(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _keys(item)


def test_kirobot_carries_no_approval_mode_memory_or_grants():
    with zipfile.ZipFile(KIROBOT) as bundle:
        keys = {
            key
            for name in bundle.namelist()
            if name.endswith(".json")
            for key in _keys(json.loads(bundle.read(name)))
        }
    forbidden = {"approval", "approvalmode", "permissions", "allowedtools", "autoapprove", "memory"}
    assert not keys & forbidden


def test_real_crew_importer_accepts_the_bundle_when_installed():
    crew_python = Path.home() / ".kiro/crew-venv/bin/python"
    if not crew_python.exists():
        pytest.skip("Kiro Crew is not installed")
    code = (
        "import sys, json; from pathlib import Path;"
        "from kiro_crew.crewmate_bundle import read_crewmate_file, crewmate_import_params;"
        "f = read_crewmate_file(Path(sys.argv[1]).read_bytes());"
        "p = crewmate_import_params(f.bundle, f);"
        "print(json.dumps({'name': p['name'], 'tz': p['crons'][0]['timezone']}))"
    )
    done = subprocess.run(
        [str(crew_python), "-c", code, str(KIROBOT)], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == {"name": "hygiene-bot", "tz": "America/Bogota"}


def test_check_captures_lists_the_m4_screenshots_until_a_human_adds_them(capsys):
    todo = check_captures.missing(ROOT)
    wanted = {rel for milestone, rel, _ in todo if milestone == "m4-bot-setup"}
    if (ROOT / "docs/permissions-reads.png").exists():
        pytest.skip("screenshots were captured")
    assert wanted == {"docs/permissions-reads.png", "docs/heartbeat-disabled.png"}
    assert check_captures.main() == 1
    assert "NEEDS HUMAN CAPTURE m4-bot-setup" in capsys.readouterr().out


def test_check_captures_flags_the_m1_doctor_transcript_while_it_is_a_pre_signin_capture():
    marked = "NEEDS HUMAN CAPTURE" in (ROOT / "docs/transcripts/doctor-status.txt").read_text()
    todo = {rel for _, rel, _ in check_captures.missing(ROOT)}
    assert ("docs/transcripts/doctor-status.txt" in todo) == marked
