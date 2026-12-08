import re
import shutil
import subprocess
from pathlib import Path

import pytest
import seed_issues

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/repo-hygiene/SKILL.md"
FINDING = re.compile(r"^\s+(HYG-\d{3})  (\S+):(\d+)$")


def frontmatter(text: str) -> dict[str, str]:
    """Parse the way Crew's skill loader does: `---` on line 1, flat `key: value` lines."""
    assert text.startswith("---\n"), "frontmatter fence must be at column 0 of line 1"
    block = text.split("\n---", 1)[0].splitlines()[1:]
    fields = {}
    for line in block:
        key, sep, value = line.partition(":")
        if sep and not line.startswith("#"):
            fields[key.strip()] = value.strip()
    return fields


def test_frontmatter_has_required_fields():
    fields = frontmatter(SKILL.read_text(encoding="utf-8"))
    assert fields["name"] == "repo-hygiene" == SKILL.parent.name
    assert len(fields["description"]) > 40
    assert fields["triggers"].startswith("[") and fields["triggers"].endswith("]")
    assert fields["always"] == "false"


def test_description_names_what_it_checks_and_that_it_is_read_only():
    description = frontmatter(SKILL.read_text(encoding="utf-8"))["description"].lower()
    assert "read-only" in description
    for word in ("key", "dependenc", "link", "todo", "1 mb", "crlf"):
        assert word in description


def test_checklist_ids_match_the_seeded_issue_ids():
    text = SKILL.read_text(encoding="utf-8")
    listed = re.findall(r"^\d\. `(HYG-\d{3})`", text, flags=re.M)
    assert listed == [issue_id for issue_id, *_ in sorted(seed_issues.ISSUES)]


def test_skill_says_report_never_fix():
    text = SKILL.read_text(encoding="utf-8")
    assert "Never fix, edit, delete, commit, or push" in text


def test_skill_requires_portable_crlf_no_stderr_suppression_and_no_short_circuit():
    from test_snippet_contract import region_lines

    frontmatter_section = "\n".join(
        region_lines(SKILL.read_text(encoding="utf-8"), "skill-frontmatter")
    )
    assert "grep -c $'\\r'" in frontmatter_section and "never `grep -P`" in frontmatter_section
    assert "bash/zsh" in frontmatter_section
    assert (
        "exit 1 means pass" in frontmatter_section
        and "exit >= 2 means check error" in frontmatter_section
    )
    assert "/dev/null" in frontmatter_section and "check error" in frontmatter_section
    assert "must not short-circuit" in frontmatter_section
    assert "HYG-007" not in frontmatter_section


def test_report_format_example_lines_are_machine_parseable():
    text = SKILL.read_text(encoding="utf-8")
    example = [line for line in text.splitlines() if FINDING.match(line)]
    assert example, "the skill should show example finding lines"
    assert "    <issue-id>  <file>:<line>" in text


def test_install_skill_target_copies_the_folder(tmp_path):
    make = shutil.which("make")
    done = subprocess.run(
        [make, "install-skill", f"SKILLS_DIR={tmp_path}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "repo-hygiene/SKILL.md").read_bytes() == SKILL.read_bytes()


def test_real_crew_parser_accepts_the_skill_when_installed():
    crew_python = Path.home() / ".kiro/crew-venv/bin/python"
    if not crew_python.exists():
        pytest.skip("Kiro Crew is not installed")
    code = (
        "import sys, json; from pathlib import Path;"
        "from kiro_crew.skills import SKILL_LOADER;"
        "from kiro_crew.frontmatter import parse_frontmatter;"
        "m = parse_frontmatter(Path(sys.argv[1]).read_text(), SKILL_LOADER);"
        "print(json.dumps({k: m[k] for k in ('name', 'description', 'always')}))"
    )
    done = subprocess.run(
        [str(crew_python), "-c", code, str(SKILL)], capture_output=True, text=True, check=False
    )
    assert done.returncode == 0, done.stderr
    assert '"name": "repo-hygiene"' in done.stdout
