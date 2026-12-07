import os
import shutil
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import remove_schedule
import seed_issues
from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent

LISTING = (
    "  ✅ 39f70d10  hygiene-checks  (At 7:00 AM -05)  [folder: (none)]  \n"
    "      owner: none (manage from CLI or the dashboard Schedule page)\n"
    "  ⏸ b5bb6fbc  daily-repo-hygiene  (At 7:00 AM -05)  [folder: (none)]  \n"
    "      bot: m_123\n"
    "  ✅ 0a1b2c3d  someone elses job  (Every 1h)  [folder: work]  \n"
)


def fake_runner(listing=LISTING, list_rc=0, remove_rc=0):
    calls = []

    def runner(exe, *args):
        calls.append(args)
        if args[:2] == ("cron", "list"):
            return SimpleNamespace(returncode=list_rc, stdout=listing, stderr="")
        return SimpleNamespace(returncode=remove_rc, stdout="", stderr="boom" if remove_rc else "")

    return runner, calls


def test_parse_jobs_reads_the_real_cron_list_format():
    assert remove_schedule.parse_jobs(LISTING) == [
        ("39f70d10", "hygiene-checks"),
        ("b5bb6fbc", "daily-repo-hygiene"),
        ("0a1b2c3d", "someone elses job"),
    ]
    assert remove_schedule.parse_jobs("No cron jobs.\n") == []


def test_only_this_repos_jobs_are_removed_and_other_jobs_are_left_alone(capsys):
    runner, calls = fake_runner()
    assert remove_schedule.remove_schedules(runner=runner, which=lambda _n: "/bin/kirocrew") == 0
    assert calls == [
        ("cron", "list"),
        ("cron", "remove", "39f70d10"),
        ("cron", "remove", "b5bb6fbc"),
    ]
    out = capsys.readouterr().out
    assert "removed schedule hygiene-checks (39f70d10)" in out
    assert "manual step" not in out


def test_no_matching_job_prints_the_manual_schedules_step(capsys):
    runner, calls = fake_runner(listing="No cron jobs.\n")
    assert remove_schedule.remove_schedules(runner=runner, which=lambda _n: "/bin/kirocrew") == 0
    assert calls == [("cron", "list")]
    out = capsys.readouterr().out
    assert "nothing to remove" in out and "Profile card, Schedules" in out


def test_missing_cli_or_a_stopped_gateway_prints_the_manual_step_without_failing(capsys):
    assert remove_schedule.remove_schedules(which=lambda _n: None) == 0
    assert "not on PATH" in capsys.readouterr().out
    runner, calls = fake_runner(list_rc=1)
    assert remove_schedule.remove_schedules(runner=runner, which=lambda _n: "/bin/kirocrew") == 0
    out = capsys.readouterr().out
    assert "gateway" in out and "Profile card, Schedules" in out
    assert calls == [("cron", "list")]


def test_a_failed_remove_exits_1_and_prints_the_manual_step(capsys):
    runner, _calls = fake_runner(remove_rc=1)
    assert remove_schedule.remove_schedules(runner=runner, which=lambda _n: "/bin/kirocrew") == 1
    out = capsys.readouterr().out
    assert "could not remove" in out and "boom" in out and "Profile card, Schedules" in out


def test_clean_region_removes_the_schedule_resets_and_deletes_the_seeded_files():
    body = "\n".join(region_lines((ROOT / "Makefile").read_text(), "make-clean-target"))
    assert "scripts/remove_schedule.py" in body
    assert "git -C sample-repo checkout -- ." in body and "git -C sample-repo clean -fd" in body
    assert "rm -rf sample-repo expected-issues.json" in body
    assert "--approval-mode" not in body


def project_copy(tmp_path):
    work = tmp_path / "work"
    (work / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "Makefile", work / "Makefile")
    for script in ["seed_issues.py", "remove_schedule.py"]:
        shutil.copy(ROOT / "scripts" / script, work / "scripts" / script)
    seed_issues.main(["--root", str(work)])
    return work


def run_make(work, path, home):
    make = shutil.which("make")
    assert make
    env = {"PATH": path, "HOME": str(home), "LC_ALL": "C.UTF-8"}
    return subprocess.run(  # noqa: S603
        [make, "clean"], cwd=work, env=env, capture_output=True, text=True, check=False
    )


def dirs_of(*names):
    found = []
    for name in names:
        exe = shutil.which(name)
        assert exe, name
        found.append(str(Path(exe).parent))
    return list(dict.fromkeys(found))


def test_make_clean_calls_cron_remove_then_resets_and_deletes(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    (work / "sample-repo/README.md").write_text("edited by a bot\n")
    (work / "sample-repo/stray.txt").write_text("untracked\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "calls.log"
    fake = bin_dir / "kirocrew"
    fake.write_text(
        "#!/bin/sh\n"
        f'echo "$@" >> "{log}"\n'
        'if [ "$1 $2" = "cron list" ]; then\n'
        '  echo "  ✅ 39f70d10  daily-repo-hygiene  (At 7:00 AM -05)  [folder: (none)]"\n'
        "fi\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    path = os.pathsep.join([str(bin_dir), *dirs_of("make", "git", "python3", "sh", "rm")])
    done = run_make(work, path, tmp_path / "home")
    assert done.returncode == 0, done.stderr
    assert log.read_text().splitlines() == ["cron list", "cron remove 39f70d10"]
    assert "removed schedule daily-repo-hygiene (39f70d10)" in done.stdout
    assert not (work / "sample-repo").exists()
    assert not (work / "expected-issues.json").exists()


def test_make_clean_without_kirocrew_prints_the_manual_step_and_still_cleans(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    path = os.pathsep.join(dirs_of("make", "git", "python3", "sh", "rm"))
    assert shutil.which("kirocrew", path=path) is None
    done = run_make(work, path, tmp_path / "home")
    assert done.returncode == 0, done.stderr
    assert "manual step" in done.stdout and "Schedules" in done.stdout
    assert not (work / "sample-repo").exists() and not (work / "expected-issues.json").exists()


def test_make_clean_resets_the_repo_before_deleting_it(tmp_path, capsys):
    """The reset runs first, so a failing reset would stop the delete."""
    work = project_copy(tmp_path)
    capsys.readouterr()
    (work / "sample-repo/.git/index").write_bytes(b"corrupt")
    path = os.pathsep.join(dirs_of("make", "git", "python3", "sh", "rm"))
    done = run_make(work, path, tmp_path / "home")
    assert done.returncode != 0
    assert (work / "sample-repo").exists()


def test_make_clean_refuses_a_symlinked_sample_repo(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    target = tmp_path / "precious"
    shutil.move(str(work / "sample-repo"), str(target))
    (work / "sample-repo").symlink_to(target)
    path = os.pathsep.join(dirs_of("make", "git", "python3", "sh", "rm"))
    done = run_make(work, path, tmp_path / "home")
    assert done.returncode != 0 and "symlink" in done.stdout
    assert (target / ".git").exists()


@pytest.mark.parametrize("name", ["daily-repo-hygiene", "hygiene-checks"])
def test_the_job_names_match_the_ones_the_docs_create(name):
    assert name in remove_schedule.JOB_NAMES
    docs = (ROOT / "README.md").read_text() + (ROOT / "docs/credits.md").read_text()
    assert name in docs
