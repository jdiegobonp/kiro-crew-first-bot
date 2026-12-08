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


def png_size(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def test_the_m4_screenshots_are_the_captured_files_and_check_captures_no_longer_lists_them():
    shots = {
        "docs/permissions-reads.png": (554, 132),
        "docs/heartbeat-disabled.png": (551, 679),
    }
    for rel, size in shots.items():
        assert png_size(ROOT / rel) == size, rel
    listed = {
        rel for milestone, rel, _ in check_captures.missing(ROOT) if milestone == "m4-bot-setup"
    }
    assert listed == set()
    guide = (ROOT / "docs/capture-needed/m4-screenshots.md").read_text(encoding="utf-8")
    assert "NEEDS HUMAN CAPTURE" not in guide and guide.count("| done |") == 2


def test_check_captures_lists_a_missing_m4_screenshot_with_its_guide(tmp_path, capsys):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/permissions-reads.png").write_bytes(b"x")
    todo = {
        rel: guide
        for milestone, rel, guide in check_captures.missing(tmp_path)
        if milestone == "m4-bot-setup"
    }
    assert todo == {"docs/heartbeat-disabled.png": "docs/capture-needed/m4-screenshots.md"}


def test_check_captures_flags_the_m1_doctor_transcript_while_it_is_a_pre_signin_capture():
    marked = "NEEDS HUMAN CAPTURE" in (ROOT / "docs/transcripts/doctor-status.txt").read_text()
    todo = {rel for _, rel, _ in check_captures.missing(ROOT)}
    assert ("docs/transcripts/doctor-status.txt" in todo) == marked


def test_check_captures_gates_the_release_on_a_real_bot_read_run(tmp_path):
    (tmp_path / "docs/transcripts").mkdir(parents=True)
    target = tmp_path / check_captures.BOT_READ_RUN

    def listed():
        return {rel for _, rel, _ in check_captures.missing(tmp_path)}

    assert check_captures.BOT_READ_RUN in listed()  # absent
    target.write_text("NEEDS HUMAN CAPTURE", encoding="utf-8")
    assert check_captures.BOT_READ_RUN in listed()  # placeholder
    five = "\n".join(f"HYG-00{n}  f.txt:{n}" for n in range(1, 6))
    target.write_text(five, encoding="utf-8")
    assert check_captures.BOT_READ_RUN in listed()  # five of six IDs
    target.write_text(five + "\nHYG-006  g.sh:1\n", encoding="utf-8")
    assert check_captures.BOT_READ_RUN not in listed()
    prose = "\n".join(f"I saw HYG-00{n} somewhere" for n in range(1, 7))
    target.write_text(prose, encoding="utf-8")
    assert check_captures.BOT_READ_RUN in listed()  # IDs only in prose do not count


def test_check_captures_points_the_m1_entry_at_the_real_transcript():
    rows = {rel: guide for _, rel, guide in check_captures.CAPTURES}
    assert rows["docs/transcripts/doctor-status.txt"] == "docs/transcripts/doctor-status.txt"
    assert (ROOT / rows["docs/transcripts/bot-read-run.txt"]).exists()


def test_bot_md_cites_the_docs_on_reads_and_the_workspace_and_warns_about_heartbeat():
    text = (ROOT / "bot/BOT.md").read_text(encoding="utf-8")
    flat = " ".join(text.split())
    assert "not covered by the docs" not in flat
    assert "allows reads without approval" in flat
    assert "not a filesystem permission boundary" in flat
    assert "Git working tree" in flat and "Tools panel" in flat
    assert "not yet proven" not in flat
    assert "in the m6 run the bot read the user's own checkout" in flat.lower()
    assert "`sample-repo/` in the repo) and reported 6/6" in flat
    assert "docs/transcripts/bot-read-run.txt" in flat
    assert "untick the Heartbeat checkbox" in flat.replace("**", "")
    assert "it is on by default" not in flat
