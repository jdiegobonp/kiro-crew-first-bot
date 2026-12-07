import json
import subprocess

import hygiene_checks
import seed_issues


def git_out(repo, *args):
    done = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=True
    )
    return done.stdout


def seed(tmp_path):
    assert seed_issues.main(["--root", str(tmp_path)]) == 0
    return tmp_path / "sample-repo", json.loads((tmp_path / "expected-issues.json").read_text())


def test_seed_plants_exactly_six_unique_issues(tmp_path):
    repo, key = seed(tmp_path)
    ids = [item["id"] for item in key]
    assert len(ids) == 6
    assert len(set(ids)) == 6
    assert all((repo / item["file"]).exists() for item in key)


def test_running_seed_twice_yields_identical_ids_and_bytes(tmp_path):
    seed(tmp_path)
    first = (tmp_path / "expected-issues.json").read_bytes()
    head = git_out(tmp_path / "sample-repo", "rev-parse", "HEAD")
    seed(tmp_path)
    assert (tmp_path / "expected-issues.json").read_bytes() == first
    again = git_out(tmp_path / "sample-repo", "rev-parse", "HEAD")
    assert again == head


def test_independent_checker_agrees_with_the_answer_key(tmp_path):
    repo, key = seed(tmp_path)
    expected = sorted((i["id"], i["file"], i["line"]) for i in key)
    assert hygiene_checks.find_issues(repo) == expected


def test_each_planted_problem_has_the_documented_shape(tmp_path):
    repo, _ = seed(tmp_path)
    assert "AKIAIOSFODNN7EXAMPLE" in (repo / "config/settings.env").read_text()
    assert (repo / "data/export.csv").stat().st_size > 1024 * 1024
    assert b"\r\n" in (repo / "scripts/build.sh").read_bytes()
    assert not (repo / "docs/setup.md").exists()
    assert (repo / "docs/usage.md").exists()


def test_seeded_repo_starts_clean_in_git(tmp_path):
    repo, _ = seed(tmp_path)
    assert git_out(repo, "status", "--porcelain") == ""


def test_checker_ignores_clean_repo(tmp_path):
    (tmp_path / "ok.md").write_text("# fine\n[a](ok.md#x) [b](https://example.com)\n")
    (tmp_path / "t.py").write_text("# TODO(#7): tracked\n")
    assert hygiene_checks.find_issues(tmp_path) == []
