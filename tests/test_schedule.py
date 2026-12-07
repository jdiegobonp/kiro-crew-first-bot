import re
from pathlib import Path

from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", ".venv", ".pytest_cache", ".ruff_cache", "__pycache__", "sample-repo", "tests"}


def repo_files(suffixes=None):
    for path in ROOT.rglob("*"):
        if set(path.relative_to(ROOT).parts) & SKIP or not path.is_file():
            continue
        if path.suffix == ".kirobot" or path.suffix in {".png"}:
            continue
        if suffixes is None or path.suffix in suffixes or path.name == "Makefile":
            yield path


def executable_lines(path: Path):
    """Lines that could run: everything in code files, fenced non-comment lines in Markdown."""
    text = path.read_text(encoding="utf-8")
    if path.suffix != ".md":
        yield from (line for line in text.splitlines() if not line.lstrip().startswith("#"))
        return
    fenced = False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif fenced and not line.lstrip().startswith("#"):
            yield line


def test_manual_trigger_region_shows_list_trigger_and_run_now():
    body = "\n".join(region_lines((ROOT / "README.md").read_text(), "schedule-manual-trigger"))
    assert "kirocrew cron list" in body
    assert "kirocrew cron trigger <job_id>" in body
    assert "Run now" in body
    assert "Never add --approval-mode auto" in body
    commands = [ln for ln in body.splitlines() if not ln.startswith("#")]
    assert all("--approval-mode" not in ln for ln in commands)


def test_no_approval_mode_auto_anywhere_it_could_run():
    offenders = [
        f"{path.relative_to(ROOT)}: {line.strip()}"
        for path in repo_files()
        for line in executable_lines(path)
        if re.search(r"--approval-mode\s+auto|approval-mode=auto", line)
    ]
    assert offenders == []


def test_every_cron_timezone_in_the_repo_is_america_bogota():
    zones = []
    for path in repo_files():
        text = path.read_text(encoding="utf-8")
        zones += re.findall(r"--timezone[ =]+\"?([A-Za-z_/]+)", text)
    assert set(zones) <= {"America/Bogota"}


def test_readme_schedule_example_is_0700_america_bogota():
    readme = " ".join((ROOT / "README.md").read_text().split())
    assert "**07:00**" in readme
    assert "**America/Bogota**" in readme


def test_m5_screenshots_are_tracked_until_a_human_adds_them():
    import check_captures

    todo = {rel for milestone, rel, _ in check_captures.missing(ROOT) if milestone == "m5-schedule"}
    present = {
        p for p in ("docs/schedule-row.png", "docs/run-usage-footer.png") if (ROOT / p).exists()
    }
    assert todo == {"docs/schedule-row.png", "docs/run-usage-footer.png"} - present
