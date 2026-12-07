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
