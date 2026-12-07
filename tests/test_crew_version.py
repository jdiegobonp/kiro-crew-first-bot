import crew_version
import pytest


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


def test_main_reports_missing_install(monkeypatch, capsys):
    monkeypatch.setattr(crew_version, "installed_version", lambda: None)
    assert crew_version.main(["--min", "0.14.2"]) == 2
    assert "not found" in capsys.readouterr().err


def test_main_exit_codes(monkeypatch, capsys):
    monkeypatch.setattr(crew_version, "installed_version", lambda: "kirocrew 0.14.3")
    assert crew_version.main(["--min", "0.14.2"]) == 0
    monkeypatch.setattr(crew_version, "installed_version", lambda: "kirocrew 0.14.1")
    assert crew_version.main(["--min", "0.14.2"]) == 1
    assert "too old" in capsys.readouterr().out
