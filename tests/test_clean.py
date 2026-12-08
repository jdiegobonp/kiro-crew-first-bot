import hashlib
import os
import shutil
import stat
import subprocess
from pathlib import Path
from types import SimpleNamespace

import clean_guard
import pytest
import remove_schedule
import seed_issues
from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent
BOT_JOB = remove_schedule.BOT_SCHEDULE
CLI_JOB = remove_schedule.CLI_JOB

LISTING = (
    f"  ✅ 39f70d10  {CLI_JOB}  (At 7:00 AM -05)  [folder: (none)]  \n"
    "      owner: none (manage from CLI or the dashboard Schedule page)\n"
    f"  ⏸ b5bb6fbc  {BOT_JOB}  (At 7:00 AM -05)  [folder: (none)]  \n"
    "      bot: m_123\n"
    "  ✅ 0a1b2c3d  hygiene-checks  (Every 1h)  [folder: work]  \n"
    "  ✅ 1b2c3d4e  daily-repo-hygiene  (At 7:00 AM -05)  [folder: other-project]  \n"
)
MANUAL = "Profile card, Schedules"


def fake_runner(listing=LISTING, list_rc=0, remove_rc=0):
    calls = []

    def runner(exe, *args):
        calls.append(args)
        if args[:2] == ("cron", "list"):
            return SimpleNamespace(returncode=list_rc, stdout=listing, stderr="")
        return SimpleNamespace(returncode=remove_rc, stdout="", stderr="boom" if remove_rc else "")

    return runner, calls


def remove(runner=None, which=lambda _n: "/bin/kirocrew"):
    runner = runner or fake_runner()[0]
    return remove_schedule.remove_schedules(runner=runner, which=which)


def test_parse_jobs_reads_the_real_cron_list_format():
    assert remove_schedule.parse_jobs(LISTING)[:2] == [("39f70d10", CLI_JOB), ("b5bb6fbc", BOT_JOB)]
    assert remove_schedule.parse_jobs("No cron jobs.\n") == []


def test_job_names_are_repo_specific_and_match_the_docs():
    assert set(remove_schedule.JOB_NAMES) == {BOT_JOB, CLI_JOB}
    assert all(name.startswith("kiro-crew-first-bot-") for name in remove_schedule.JOB_NAMES)
    docs = (ROOT / "README.md").read_text() + (ROOT / "docs/credits.md").read_text()
    for name in remove_schedule.JOB_NAMES:
        assert name in docs
    assert BOT_JOB in (ROOT / "scripts/build_kirobot.py").read_text()


def test_only_exactly_named_jobs_are_removed_after_printing_the_plan(capsys):
    runner, calls = fake_runner()
    assert remove(runner) == 0
    assert calls == [
        ("cron", "list"),
        ("cron", "remove", "39f70d10"),
        ("cron", "remove", "b5bb6fbc"),
    ]
    out = capsys.readouterr().out
    plan = out.index("will remove")
    assert plan < out.index(f"removed schedule {CLI_JOB} (39f70d10)")
    assert "0a1b2c3d" not in out and "1b2c3d4e" not in out  # same-looking names in other folders


def test_the_manual_step_is_printed_even_after_a_successful_remove(capsys):
    assert remove() == 0
    assert MANUAL in capsys.readouterr().out


def test_a_listing_with_only_the_cli_job_removes_it_and_still_prints_the_manual_step(capsys):
    listing = f"  ✅ 39f70d10  {CLI_JOB}  (At 7:00 AM -05)  [folder: (none)]  \n"
    runner, calls = fake_runner(listing=listing)
    assert remove(runner) == 0
    assert calls == [("cron", "list"), ("cron", "remove", "39f70d10")]
    out = capsys.readouterr().out
    assert f"removed schedule {CLI_JOB}" in out
    assert MANUAL in out and "unverified" in out and BOT_JOB in out


def test_no_matching_job_missing_cli_or_stopped_gateway_print_the_manual_step(capsys):
    runner, calls = fake_runner(listing="No cron jobs.\n")
    assert remove(runner) == 0 and calls == [("cron", "list")]
    assert "nothing to remove" in capsys.readouterr().out
    assert remove(which=lambda _n: None) == 0
    assert "not on PATH" in capsys.readouterr().out
    runner, calls = fake_runner(list_rc=1)
    assert remove(runner) == 0 and calls == [("cron", "list")]
    assert "gateway" in capsys.readouterr().out


@pytest.mark.parametrize("args", [dict(), dict(listing="No cron jobs.\n"), dict(list_rc=1)])
def test_every_path_prints_the_manual_step(args, capsys):
    remove(fake_runner(**args)[0])
    assert MANUAL in capsys.readouterr().out
    remove(which=lambda _n: None)
    assert MANUAL in capsys.readouterr().out


def test_a_failed_remove_exits_1_and_prints_the_manual_step(capsys):
    runner, _calls = fake_runner(remove_rc=1)
    assert remove(runner) == 1
    out = capsys.readouterr().out
    assert "could not remove" in out and "boom" in out and MANUAL in out


def test_clean_region_guards_removes_the_schedule_resets_and_deletes_the_seeded_files():
    body = "\n".join(region_lines((ROOT / "Makefile").read_text(), "make-clean-target"))
    guard, schedule = body.index("clean_guard.py"), body.index("remove_schedule.py")
    reset, delete = body.index("git -C sample-repo checkout -- ."), body.index("rm -rf")
    assert guard < schedule < reset < delete
    assert "git -C sample-repo clean -fd" in body
    assert "rm -rf sample-repo expected-issues.json" in body
    assert "--approval-mode" not in body
    assert body.count('cd "$(ROOT)"') == 1  # one anchored chain
    recipe = body.split("clean:", 1)[1]
    assert recipe.count("&&") >= 5 and "||" in recipe  # steps are chained, not separate lines
    assert len([ln for ln in recipe.splitlines()[1:] if ln.startswith("\t@")]) == 1


def git(repo, *args, env=None):
    git_exe = shutil.which("git")
    assert git_exe
    done = subprocess.run(  # noqa: S603
        [git_exe, "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, **(env or {})},
    )
    return done.stdout


def project_copy(tmp_path):
    work = tmp_path / "my work dir"
    (work / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "Makefile", work / "Makefile")
    for script in ["seed_issues.py", "remove_schedule.py", "clean_guard.py"]:
        shutil.copy(ROOT / "scripts" / script, work / "scripts" / script)
    seed_issues.main(["--root", str(work)])
    return work


def run_make(work, path, home, cwd=None, *extra):
    make = shutil.which("make")
    assert make
    env = {"PATH": path, "HOME": str(home), "LC_ALL": "C.UTF-8"}
    return subprocess.run(  # noqa: S603
        [make, "-f", str(work / "Makefile"), "clean", *extra],
        cwd=cwd or work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def dirs_of(*names):
    found = []
    for name in names:
        exe = shutil.which(name)
        assert exe, name
        found.append(str(Path(exe).parent))
    return list(dict.fromkeys(found))


def plain_path():
    path = os.pathsep.join(dirs_of("make", "git", "python3", "sh", "rm"))
    assert shutil.which("kirocrew", path=path) is None
    return path


def digest(folder):
    """Hash of every file name and byte under folder, .git included."""
    h = hashlib.sha256()
    for item in sorted(Path(folder).rglob("*")):
        h.update(str(item.relative_to(folder)).encode())
        if item.is_file() and not item.is_symlink():
            h.update(item.read_bytes())
    return h.hexdigest()


def foreign_repo(folder):
    folder.mkdir(parents=True)
    (folder / "app.py").write_text("print('mine')\n")
    git(folder, "init", "-q", "-b", "main")
    git(folder, "add", "-A")
    git(folder, "-c", "user.name=me", "-c", "user.email=me@example.com", "commit", "-qm", "mine")
    (folder / "app.py").write_text("print('uncommitted work')\n")
    (folder / "notes.txt").write_text("untracked\n")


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
        f'  echo "  ✅ 39f70d10  {BOT_JOB}  (At 7:00 AM -05)  [folder: (none)]"\n'
        "fi\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    path = os.pathsep.join([str(bin_dir), *dirs_of("make", "git", "python3", "sh", "rm")])
    done = run_make(work, path, tmp_path / "home")
    assert done.returncode == 0, done.stderr
    assert log.read_text().splitlines() == ["cron list", "cron remove 39f70d10"]
    assert f"removed schedule {BOT_JOB} (39f70d10)" in done.stdout
    assert MANUAL in done.stdout  # printed even though the job was removed
    assert not (work / "sample-repo").exists()
    assert not (work / "expected-issues.json").exists()


def test_make_clean_without_kirocrew_prints_the_manual_step_and_still_cleans(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode == 0, done.stderr
    assert "manual step" in done.stdout and "Schedules" in done.stdout
    assert not (work / "sample-repo").exists() and not (work / "expected-issues.json").exists()


def test_make_clean_runs_from_another_directory_against_the_makefiles_own_folder(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    elsewhere = tmp_path / "elsewhere"
    foreign_repo(elsewhere / "sample-repo")  # a lookalike in the directory make is run from
    (elsewhere / "scripts").mkdir()
    shutil.copy(ROOT / "scripts/remove_schedule.py", elsewhere / "scripts")
    before = digest(elsewhere)
    done = run_make(work, plain_path(), tmp_path / "home", cwd=elsewhere)
    assert done.returncode == 0, done.stderr
    assert not (work / "sample-repo").exists()
    assert digest(elsewhere) == before


def test_make_clean_resets_the_repo_before_deleting_it(tmp_path, capsys):
    """A failing reset stops the delete: here the seed's history is intact but the index is not."""
    work = project_copy(tmp_path)
    capsys.readouterr()
    (work / "sample-repo/.git/index").write_bytes(b"corrupt")
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0
    assert (work / "sample-repo").exists()


def test_make_clean_refuses_a_symlinked_sample_repo(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    target = tmp_path / "precious"
    shutil.move(str(work / "sample-repo"), str(target))
    (work / "sample-repo").symlink_to(target)
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0 and "symlink" in done.stderr
    assert (target / ".git").exists()


def test_make_clean_refuses_a_foreign_git_repo_and_leaves_every_byte_alone(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    shutil.rmtree(work / "sample-repo")
    foreign_repo(work / "sample-repo")
    before = digest(work / "sample-repo")
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0
    assert (
        "not the repo `make seed` created" in done.stderr and "Nothing was changed" in done.stderr
    )
    assert "manual step" not in done.stdout  # refused before the schedule step ran
    assert digest(work / "sample-repo") == before
    assert (work / "sample-repo/notes.txt").read_text() == "untracked\n"
    assert (work / "sample-repo/app.py").read_text() == "print('uncommitted work')\n"
    assert (work / "expected-issues.json").exists()


def test_make_clean_refuses_a_plain_directory_and_leaves_every_byte_alone(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    shutil.rmtree(work / "sample-repo")
    (work / "sample-repo").mkdir()
    (work / "sample-repo/thesis.txt").write_text("three years of work\n")
    before = digest(work / "sample-repo")
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0 and "not a git repository of its own" in done.stderr
    assert digest(work / "sample-repo") == before


def test_make_clean_refuses_a_seed_lookalike_with_extra_history(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    repo = work / "sample-repo"
    (repo / "extra.txt").write_text("more\n")
    git(repo, "add", "-A")
    git(
        repo,
        "-c",
        "user.name=seed",
        "-c",
        f"user.email={seed_issues.SEED_EMAIL}",
        "commit",
        "-qm",
        "x",
    )
    before = digest(repo)
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0 and digest(repo) == before


def test_make_clean_refuses_when_sample_repo_has_another_git_worktree(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    repo = work / "sample-repo"
    bot_tree = tmp_path / "bot-tree"
    git(repo, "worktree", "add", "-q", "-b", "bot/work", str(bot_tree))
    (bot_tree / "bot-notes.txt").write_text("the bot's copy\n")
    before = digest(bot_tree)
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0
    assert "other git worktrees" in done.stderr and "bot-tree" in done.stderr
    assert repo.exists() and digest(bot_tree) == before
    git(repo, "worktree", "remove", "--force", str(bot_tree))
    git(repo, "branch", "-D", "bot/work")  # the worktree's branch is refused on its own
    assert run_make(work, plain_path(), tmp_path / "home").returncode == 0
    assert not repo.exists()


def test_v7_make_clean_never_deletes_a_linked_crew_bot_worktree_even_under_make_i(tmp_path, capsys):
    """V7: make clean must never remove a linked bot worktree or its uncommitted changes."""
    work = project_copy(tmp_path)
    capsys.readouterr()
    repo = work / "sample-repo"
    bot_tree = tmp_path / "crew-hygiene-bot-wt"
    git(repo, "worktree", "add", "-q", "-b", "crew/hygiene-bot/sample-repo", str(bot_tree))
    (bot_tree / "scripts/build.sh").write_text("uncommitted edit in bot worktree\n")
    (bot_tree / "untracked.tmp").write_text("leftover\n")
    before_bot = digest(bot_tree)
    before_main = digest(repo)
    for flags in ([], ["-i"]):
        done = run_make(work, plain_path(), tmp_path / "home", None, *flags)
        assert "other git worktrees" in done.stderr, flags
        assert bot_tree.exists() and digest(bot_tree) == before_bot, flags
        assert repo.exists() and digest(repo) == before_main, flags
        assert (work / "expected-issues.json").exists(), flags


def test_make_i_cannot_skip_the_guard(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    shutil.rmtree(work / "sample-repo")
    foreign_repo(work / "sample-repo")
    before = digest(work / "sample-repo")
    for flags in (["-i"], ["--ignore-errors"], ["-k"]):
        done = run_make(work, plain_path(), tmp_path / "home", None, *flags)
        assert "not the repo `make seed` created" in done.stderr, flags
        assert digest(work / "sample-repo") == before, flags
        assert (work / "expected-issues.json").exists(), flags


def test_make_clean_works_from_a_path_with_spaces_and_acts_only_on_that_repo(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    assert " " in str(work)
    elsewhere = tmp_path / "other place"
    foreign_repo(elsewhere / "sample-repo")
    before = digest(elsewhere)
    for cwd in (work, elsewhere):
        seed_issues.main(["--root", str(work)])
        capsys.readouterr()
        done = run_make(work, plain_path(), tmp_path / "home", cwd)
        assert done.returncode == 0, done.stderr
        assert not (work / "sample-repo").exists()
    assert digest(elsewhere) == before


def test_make_clean_refuses_an_extra_local_branch_and_leaves_files_untouched(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    repo = work / "sample-repo"
    git(repo, "branch", "bot/draft")
    before = digest(repo)
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0
    assert "local branches" in done.stderr and "bot/draft" in done.stderr
    assert "Nothing was changed" in done.stderr
    assert digest(repo) == before and (work / "expected-issues.json").exists()
    git(repo, "branch", "-D", "bot/draft")
    assert run_make(work, plain_path(), tmp_path / "home").returncode == 0


def test_make_clean_refuses_a_stash_and_leaves_files_untouched(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    repo = work / "sample-repo"
    (repo / "README.md").write_text("work in progress\n")
    identity = ["-c", "user.name=me", "-c", "user.email=me@example.com"]
    git(repo, *identity, "stash", "push", "-q")
    before = digest(repo)
    assert "stash@{0}" in git(repo, "stash", "list")
    done = run_make(work, plain_path(), tmp_path / "home")
    assert done.returncode != 0
    assert "git stash" in done.stderr and "Nothing was changed" in done.stderr
    assert digest(repo) == before and (work / "expected-issues.json").exists()
    git(repo, "stash", "drop", "-q")
    assert run_make(work, plain_path(), tmp_path / "home").returncode == 0


def seeded_for_root_tests(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    (work / "sample-repo/README.md").write_text("uncommitted\n")
    return work, digest(work / "sample-repo")


def test_make_clean_refuses_when_root_is_empty_or_has_no_makefile(tmp_path, capsys):
    work, before = seeded_for_root_tests(tmp_path, capsys)
    elsewhere = tmp_path / "no makefile here"
    elsewhere.mkdir()
    for root in ("", str(elsewhere), str(tmp_path / "missing")):
        done = run_make(work, plain_path(), tmp_path / "home", None, f"ROOT={root}")
        assert done.returncode != 0, root
        assert "cannot locate this Makefile's folder" in done.stderr, root
        assert digest(work / "sample-repo") == before, root
        assert (work / "expected-issues.json").exists(), root


def test_make_clean_refuses_with_a_message_when_root_cannot_be_resolved(tmp_path, capsys):
    work, before = seeded_for_root_tests(tmp_path, capsys)
    extra = tmp_path / "extra.mk"
    extra.write_text("# extra makefile\n")
    make = shutil.which("make")
    assert make
    env = {"PATH": plain_path(), "HOME": str(tmp_path / "home"), "MAKEFILES": str(extra)}
    done = subprocess.run(  # noqa: S603
        [make, "-f", str(work / "Makefile"), "clean"],
        cwd=work,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode != 0 and "cannot locate this Makefile's folder" in done.stderr
    assert digest(work / "sample-repo") == before

    double = tmp_path / "two  spaces"
    shutil.copytree(work, double)
    done = run_make(double, plain_path(), tmp_path / "home", tmp_path)
    assert done.returncode != 0 and "cannot locate this Makefile's folder" in done.stderr
    assert (double / "sample-repo").exists()


def test_guard_unit_cases(tmp_path, capsys):
    work = project_copy(tmp_path)
    capsys.readouterr()
    repo = work / "sample-repo"
    assert clean_guard.problems(repo) == []
    assert clean_guard.problems(work / "absent") == []
    assert clean_guard.main([str(repo)]) == 0
    linked = tmp_path / "linked"
    git(repo, "worktree", "add", "-q", "-b", "other", str(linked))
    assert any("worktree" in p for p in clean_guard.problems(repo))
    assert any("not a git repository of its own" in p for p in clean_guard.problems(linked))
    assert clean_guard.main([str(repo)]) == 1
    assert "Nothing was changed" in capsys.readouterr().err
    git(repo, "worktree", "remove", "--force", str(linked))
    git(repo, "branch", "-D", "other")
    assert clean_guard.problems(repo) == []
    git(repo, "branch", "side")
    assert any("local branches" in p and "side" in p for p in clean_guard.problems(repo))
    git(repo, "branch", "-D", "side")
    git(repo, "checkout", "-q", "--detach")  # HEAD on no branch: the seed's own branch is extra
    assert any("local branches" in p for p in clean_guard.problems(repo))
    file_path = tmp_path / "file"
    file_path.write_text("x")
    assert any("not a directory" in p for p in clean_guard.problems(file_path))


def test_the_guard_fingerprint_is_the_seed_commit_identity():
    assert clean_guard.FINGERPRINT == (
        "seed@example.invalid seed: sample repo with six planted hygiene issues"
    )


def test_readme_documents_the_guard_the_worktree_check_and_the_unverified_schedule_listing():
    flat = " ".join((ROOT / "README.md").read_text().split())
    assert "scripts/clean_guard.py" in flat and "worktree list" in flat
    assert "your own cloned repo is refused" in flat
    assert (
        "Whether a schedule created in the dashboard appears in `kirocrew cron list` is unverified"
        in flat
    )
    assert "always prints the manual step" in flat
