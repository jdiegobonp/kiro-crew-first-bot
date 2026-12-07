import os
import shutil
import subprocess
from pathlib import Path

import crew_version
import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_parse_plain_and_prefixed_versions():
    assert crew_version.parse_version("0.14.2") == (0, 14, 2, True)
    assert crew_version.parse_version("kirocrew 0.14.3\n") == (0, 14, 3, True)


def test_parse_rejects_text_without_a_version():
    with pytest.raises(ValueError):
        crew_version.parse_version("kirocrew: command not found")


@pytest.mark.parametrize(
    ("found", "minimum", "expected"),
    [
        ("kirocrew 0.14.2", "0.14.2", True),
        ("kirocrew 0.14.3", "0.14.2", True),
        ("kirocrew 0.15.0", "0.14.2", True),
        ("kirocrew 1.0.0", "0.14.2", True),
        ("kirocrew 0.14.1", "0.14.2", False),
        ("kirocrew 0.9.9", "0.14.2", False),
        ("kirocrew 0.15.0-rc.6", "0.15.0", False),
    ],
)
def test_meets_minimum(found, minimum, expected):
    assert crew_version.meets_minimum(found, minimum) is expected


def _raise(exc):
    def fake():
        raise exc

    return fake


def test_main_reports_missing_install(monkeypatch, capsys):
    monkeypatch.setattr(crew_version, "installed_version", _raise(crew_version.NotInstalled()))
    assert crew_version.main(["--min", "0.14.2"]) == 2
    assert "not found" in capsys.readouterr().err


def test_main_exit_codes(monkeypatch, capsys):
    monkeypatch.setattr(crew_version, "installed_version", lambda: "kirocrew 0.14.3")
    assert crew_version.main(["--min", "0.14.2"]) == 0
    monkeypatch.setattr(crew_version, "installed_version", lambda: "kirocrew 0.14.1")
    assert crew_version.main(["--min", "0.14.2"]) == 1
    assert "too old" in capsys.readouterr().out


def test_main_distinguishes_unreadable_version_from_missing(monkeypatch, capsys):
    monkeypatch.setattr(
        crew_version, "installed_version", _raise(crew_version.VersionUnreadable("boom"))
    )
    assert crew_version.main(["--min", "0.14.2"]) == 3
    err = capsys.readouterr().err
    assert "unreadable" in err and "not found" not in err


def test_main_treats_unparseable_output_as_unreadable(monkeypatch):
    monkeypatch.setattr(crew_version, "installed_version", lambda: "hello world")
    assert crew_version.main(["--min", "0.14.2"]) == 3


def _fake_run(monkeypatch, returncode, stdout="", stderr=""):
    monkeypatch.setattr(crew_version.shutil, "which", lambda _name: "/fake/kirocrew")
    done = subprocess.CompletedProcess([], returncode, stdout=stdout, stderr=stderr)
    monkeypatch.setattr(crew_version.subprocess, "run", lambda *a, **k: done)


def test_installed_version_reads_stdout(monkeypatch):
    _fake_run(monkeypatch, 0, stdout="kirocrew 0.14.3\n")
    assert crew_version.installed_version() == "kirocrew 0.14.3"


def test_installed_version_falls_back_to_stderr(monkeypatch):
    _fake_run(monkeypatch, 0, stderr="kirocrew 0.14.3\n")
    assert crew_version.installed_version() == "kirocrew 0.14.3"


def test_installed_version_checks_the_return_code(monkeypatch):
    _fake_run(monkeypatch, 1, stdout="kirocrew 0.14.3", stderr="crashed")
    with pytest.raises(crew_version.VersionUnreadable, match="exited 1"):
        crew_version.installed_version()


def test_installed_version_rejects_silent_success(monkeypatch):
    _fake_run(monkeypatch, 0)
    with pytest.raises(crew_version.VersionUnreadable):
        crew_version.installed_version()


def test_installed_version_not_installed(monkeypatch):
    monkeypatch.setattr(crew_version.shutil, "which", lambda _name: None)
    with pytest.raises(crew_version.NotInstalled):
        crew_version.installed_version()


def _make_setup(tmp_path, fake_body):
    fake = tmp_path / "bin" / "kirocrew"
    fake.parent.mkdir()
    fake.write_text(f"#!/bin/sh\n{fake_body}\n")
    fake.chmod(0o755)
    marker = tmp_path / "installer-ran"
    installer = tmp_path / "installer.sh"
    installer.write_text(f"touch {marker}\n")
    env = {**os.environ, "PATH": f"{fake.parent}:{os.environ['PATH']}", "HOME": str(tmp_path)}
    cmd = [shutil.which("make"), "setup", f"CREW_INSTALLER=file://{installer}"]
    done = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, check=False)
    return done, marker


def test_make_setup_does_not_reinstall_over_an_unreadable_install(tmp_path):
    done, marker = _make_setup(tmp_path, "echo broken >&2; exit 7")
    assert done.returncode != 0
    assert "exited 7" in done.stderr
    assert not marker.exists(), "installer must not run over an existing install"


def test_make_setup_installs_when_the_install_is_too_old(tmp_path):
    done, marker = _make_setup(tmp_path, 'echo "kirocrew 0.1.0"')
    assert marker.exists(), done.stderr
