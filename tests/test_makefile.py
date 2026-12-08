import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def dry_run(target, env_port=None, *args):
    env = {k: v for k, v in os.environ.items() if k != "KIROCREW_PORT"}
    if env_port:
        env["KIROCREW_PORT"] = env_port
    cmd = [shutil.which("make"), "-n", target, *args]
    done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    return done.stdout


def test_check_gateway_defaults_to_port_5476():
    assert "localhost:5476" in dry_run("check-gateway")


def test_check_gateway_follows_kirocrew_port():
    assert "localhost:5477" in dry_run("check-gateway", "5477")


def test_explicit_port_overrides_kirocrew_port():
    assert "localhost:6000" in dry_run("check-gateway", "5477", "PORT=6000")


def test_setup_comment_explains_agent_only():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "--agent-only: non-interactive" in makefile


def test_makefile_prefers_venv_python_then_python3():
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    assert "PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)" in makefile


def test_check_python_guard_passes_and_rejects_too_old_or_missing_interpreter():
    make = shutil.which("make")
    fix = "uv venv --clear --python 3.12 && uv pip install -r requirements-dev.txt"

    ok = subprocess.run(
        [make, "--no-print-directory", "check-python"], cwd=ROOT, capture_output=True, text=True
    )
    assert ok.returncode == 0
    assert ok.stdout == "" and ok.stderr == ""

    fail = subprocess.run(
        [make, "--no-print-directory", "check-python", "PYTHON_MIN=99.0"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert fail.returncode != 0
    assert "need >= 99.0" in fail.stderr
    assert fix in fail.stderr
    assert "make setup" not in fail.stderr
    assert "/" in fail.stderr  # includes resolved sys.executable path

    missing = subprocess.run(
        [make, "--no-print-directory", "check-python", "PYTHON=does-not-exist"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert missing.returncode != 0
    assert "does-not-exist not found" in missing.stderr
    assert fix in missing.stderr


def test_all_scripts_and_tests_parse_under_python_3_9_without_3_10_only_apis():
    import ast

    py_files = sorted(list((ROOT / "scripts").glob("*.py")) + list((ROOT / "tests").glob("*.py")))
    assert py_files
    for path in py_files:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(path), feature_version=(3, 9))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "zip"
            ):
                assert all(kw.arg != "strict" for kw in node.keywords), f"{path}:{node.lineno}"
            if isinstance(node, ast.ImportFrom) and node.module == "datetime":
                assert all(a.name != "UTC" for a in node.names), f"{path}:{node.lineno}"
            if isinstance(node, ast.Attribute):
                assert node.attr != "UTC", f"{path}:{node.lineno}"
