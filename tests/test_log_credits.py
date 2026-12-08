import csv
import re
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import check_captures
import log_credits
import pytest
from test_snippet_contract import region_lines

ROOT = Path(__file__).resolve().parent.parent
T0 = datetime(2026, 12, 8, 12, 0, 0, tzinfo=timezone.utc)


@pytest.fixture
def logs(tmp_path):
    return tmp_path / "credits-log.csv", tmp_path / "runs.log"


def log(logs, trigger="manual", credits="0.4", model="auto", source="usage-footer"):
    csv_path, runs = logs
    log_credits.append_row(trigger, model, credits, source, csv_path, runs, now=T0)


@pytest.mark.parametrize("bad", ["", "   ", "abc", "-1", "nan", "inf", "1,5"])
def test_empty_or_invalid_credits_are_rejected_and_nothing_is_written(logs, bad):
    with pytest.raises(ValueError, match="credits"):
        log(logs, credits=bad)
    assert not logs[0].exists() and not logs[1].exists()


def test_the_cli_rejects_an_empty_credits_value_with_exit_2(logs, capsys):
    args = ["--trigger", "manual", "--model", "auto", "--credits", "", "--source", "usage-footer"]
    code = log_credits.main([*args, "--csv", str(logs[0]), "--runs-log", str(logs[1])])
    assert code == 2
    assert "credits is empty" in capsys.readouterr().err
    assert not logs[0].exists() and not logs[1].exists()


def test_each_run_adds_exactly_one_row_and_one_runs_log_line(logs):
    log(logs, "manual", "0.4")
    log(logs, "scheduled", "0.25", model="qwen3-coder-next", source="goals-tab")
    rows = list(csv.DictReader(logs[0].open()))
    assert [list(r) for r in rows][0] == ["timestamp", "trigger", "model", "credits", "source"]
    assert [(r["trigger"], r["credits"], r["source"]) for r in rows] == [
        ("manual", "0.4", "usage-footer"),
        ("scheduled", "0.25", "goals-tab"),
    ]
    assert rows[0]["timestamp"] == "2026-12-08T12:00:00Z"
    assert logs[0].read_text().count("timestamp,trigger") == 1
    assert logs[1].read_text().splitlines() == [
        "2026-12-08T12:00:00Z  manual  auto",
        "2026-12-08T12:00:00Z  scheduled  qwen3-coder-next",
    ]


def test_trigger_source_and_model_are_validated(logs):
    with pytest.raises(ValueError):
        log(logs, trigger="weekly")
    with pytest.raises(ValueError):
        log(logs, source="guess")
    with pytest.raises(ValueError):
        log(logs, model="  ")
    assert not logs[0].exists()


def test_check_passes_when_rows_match_runs_log(logs):
    for _ in range(3):
        log(logs)
    assert log_credits.check(*logs) == []
    assert log_credits.main(["--check", "--csv", str(logs[0]), "--runs-log", str(logs[1])]) == 0


def test_check_fails_when_the_counts_differ_or_a_value_was_blanked(logs, capsys):
    for _ in range(3):
        log(logs)
    logs[1].write_text("\n".join(logs[1].read_text().splitlines()[:2]) + "\n")
    assert any("3 rows but runs.log records 2" in p for p in log_credits.check(*logs))
    assert log_credits.main(["--check", "--csv", str(logs[0]), "--runs-log", str(logs[1])]) == 1
    assert "3 rows" in capsys.readouterr().err
    logs[1].write_text("a\nb\nc\n")
    logs[0].write_text(logs[0].read_text().replace(",0.4,", ",,", 1))
    assert any("row 1" in p and "empty" in p for p in log_credits.check(*logs))


def test_check_fails_when_nothing_was_logged(logs):
    assert log_credits.check(*logs)
    assert log_credits.main(["--check", "--csv", str(logs[0]), "--runs-log", str(logs[1])]) == 1


def test_release_needs_three_runs_with_a_scheduled_and_a_manual_one(logs):
    log(logs, "manual")
    log(logs, "manual")
    assert any("at least 3" in p for p in log_credits.release_problems(*logs))
    log(logs, "manual")
    assert log_credits.release_problems(*logs) == ["no scheduled run logged"]
    log(logs, "scheduled")
    assert log_credits.release_problems(*logs) == []


def test_summary_reports_the_average_and_runs_per_free_tier_month(logs, capsys):
    for credits, trigger in [("0.4", "manual"), ("0.6", "scheduled"), ("0.5", "manual")]:
        log(logs, trigger, credits)
    assert log_credits.summary(logs[0]) == [
        "runs: 3 (scheduled 1, manual 2)",
        "average credits per run: 0.500",
        "runs per 50-credit month: 100",
    ]
    assert log_credits.main(["--summary", "--csv", str(logs[0])]) == 0
    assert "average credits per run: 0.500" in capsys.readouterr().out


def test_summary_of_a_free_run_does_not_divide_by_zero(logs):
    log(logs, credits="0")
    assert log_credits.summary(logs[0])[2] == "runs per 50-credit month: unbounded (average is 0)"
    assert log_credits.parse_credits("0.40") == Decimal("0.40")


def test_make_targets_region_has_both_targets_and_fits():
    body = "\n".join(region_lines((ROOT / "Makefile").read_text(), "credits-make-targets"))
    assert "log-credits:" in body and "check-credits-log:" in body
    assert "log_credits.py --check" in body and "--credits" in body
    assert "--approval-mode" not in body


def test_zero_token_job_syntax_is_the_verified_one():
    body = "\n".join(region_lines((ROOT / "docs/credits.md").read_text(), "zero-token-cron-job"))
    code = "\n".join(line for line in body.splitlines() if not line.lstrip().startswith("#"))
    assert "kirocrew cron add" in code and "--command" in code
    assert '--cron "0 7 * * *"' in code and "--timezone America/Bogota" in code
    assert "--every" not in code and "--agent" not in code
    assert "--approval-mode" not in code
    assert "Never add --approval-mode auto" in body


def test_credits_doc_lists_the_four_fallbacks_real_manual_runs_and_pending_placeholders():
    text = (ROOT / "docs/credits.md").read_text(encoding="utf-8")
    for needle in ["Pin a low-multiplier model", "Run weekly", "Manual trigger only", "zero-token"]:
        assert needle.lower() in text.lower()
    assert "0.05x" in text and "0.15x" in text and "1.0x" in text
    for measured in ("0.81", "0.45", "0.42", "1.02", "2.70", "44s", "10s", "14s", "1m 4s"):
        assert measured in text
    assert "cancelled" in text.lower() and "`0` credits" in text
    assert "kirocrew usage" in text and "2026-12-08     2.70      4" in text
    assert "minute precision" in text.lower()
    assert "Cron Job Result" in text and "Kind: Cron Job (<job_id>)" in text
    for m8_needle in ("1.33", "5 turns", "4.03", "9 turns", "12:51", "12:40"):
        assert m8_needle in text
    assert "idle hour start" not in text.lower()
    assert "started at `2026-12-08 12:40" not in text
    if "NEEDS HUMAN CAPTURE" in text:
        table = text.split("| Field | Value |", 1)[1].split("\n\n", 1)[0]
        pending_rows = [
            line for line in table.splitlines() if "Scheduled run" in line or "idle hour" in line
        ]
        assert len(pending_rows) == 2
        for row in pending_rows:
            assert "NEEDS HUMAN CAPTURE" in row
            assert re.findall(r"<[^>]+>", row), "pending rows must keep placeholders"


def test_docs_explain_cron_job_result_label_and_never_claim_a_scheduled_run_before_one_is_logged():
    rows = list(csv.DictReader((ROOT / "credits-log.csv").open(encoding="utf-8")))
    has_scheduled = any(r["trigger"] == "scheduled" for r in rows)

    for rel in ("docs/credits.md", "docs/capture-needed/m9-credits.md"):
        text = " ".join((ROOT / rel).read_text(encoding="utf-8").split())
        assert "Cron Job Result" in text and "<job_id>" in text
        assert "trigger=manual" in text

    if not has_scheduled:
        forbidden = [
            r"\bthe real cron run\b",
            r"\breal cron run\b",
            r"\bcaptured a scheduled run\b",
            r"\bscheduled run (?:was|cost|took|used)\b",
            r"\btime-triggered run (?:was|cost|took|used)\b",
        ]
        for rel in ("README.md", "bot/BOT.md", "docs/credits.md"):
            text = " ".join((ROOT / rel).read_text(encoding="utf-8").split())
            for pat in forbidden:
                assert not re.search(pat, text, re.IGNORECASE), (
                    f"{rel} matches {pat!r} while credits-log.csv has no trigger=scheduled row"
                )


def test_repo_credits_log_has_the_four_manual_runs_and_still_needs_a_scheduled_run():
    csv_path, runs_path = ROOT / "credits-log.csv", ROOT / "runs.log"
    assert log_credits.check(csv_path, runs_path) == []
    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    assert len(rows) == 4
    assert all(
        r["trigger"] == "manual" and r["model"] == "auto" and r["source"] == "usage-footer"
        for r in rows
    )
    assert [Decimal(r["credits"]) for r in rows] == [
        Decimal("0.81"),
        Decimal("0.45"),
        Decimal("0.42"),
        Decimal("1.02"),
    ]
    assert sum(Decimal(r["credits"]) for r in rows) == Decimal("2.70")
    assert log_credits.release_problems(csv_path, runs_path) == ["no scheduled run logged"]


def test_check_captures_tracks_the_credits_log_and_doc_until_a_human_captures_them(tmp_path):
    def listed(root):
        return {rel for m, rel, _ in check_captures.missing(root) if m == "m9-credits"}

    assert listed(tmp_path) == {"credits-log.csv", "docs/credits.md"}
    csv_path, runs = tmp_path / "credits-log.csv", tmp_path / "runs.log"
    for trigger in ["manual", "scheduled", "manual"]:
        log_credits.append_row(trigger, "auto", "0.4", "usage-footer", csv_path, runs)
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/credits.md").write_text("measured: 0.4 per run\n")
    assert listed(tmp_path) == set()
    (tmp_path / "docs/credits.md").write_text("NEEDS HUMAN CAPTURE\n")
    assert listed(tmp_path) == {"docs/credits.md"}


def test_in_this_repo_the_credits_captures_are_listed_until_real_data_exists():
    text = (ROOT / "docs/credits.md").read_text(encoding="utf-8")
    todo = {rel for m, rel, _ in check_captures.missing(ROOT) if m == "m9-credits"}
    if "NEEDS HUMAN CAPTURE" in text:
        assert "docs/credits.md" in todo
    else:
        assert log_credits.release_problems(ROOT / "credits-log.csv", ROOT / "runs.log") == []


def flat(rel):
    return " ".join((ROOT / rel).read_text(encoding="utf-8").split())


def test_the_watcher_is_not_called_free_and_nothing_says_the_schedule_is_the_only_wake_up():
    readme, bot = flat("README.md"), flat("bot/BOT.md")
    assert (
        "Watching its tasks" in readme
        and "Whether its checks spend credits is unverified" in readme
    )
    assert "matters" not in readme.split("Watching its tasks", 1)[1][:400]
    assert "idle wakes cost credits is unverified" in readme
    for text in (readme, bot):
        assert "only wake-up" not in text and "are the only wake-ups" not in text
    assert "Watching its tasks" in bot and "unverified" in bot


def test_the_capture_guide_and_credits_doc_ask_for_an_idle_hour_measurement():
    guide, doc = flat("docs/capture-needed/m9-credits.md"), flat("docs/credits.md")
    assert "idle" in guide and "Settings > Overview > Usage" in guide
    assert "idle hour" in doc.lower() and "unverified" in doc


def test_no_concrete_credit_number_in_the_log_credits_examples():
    assert "CREDITS=0." not in (ROOT / "README.md").read_text()
    assert "CREDITS=0." not in (ROOT / "Makefile").read_text()
    assert "CREDITS=<number>" in (ROOT / "Makefile").read_text()


def test_zero_token_job_quotes_the_working_directory_and_has_real_output_attached():
    text = (ROOT / "docs/credits.md").read_text(encoding="utf-8")
    code = "\n".join(region_lines(text, "zero-token-cron-job"))
    assert '--command "cd \\"$PWD\\" && python3 scripts/hygiene_checks.py sample-repo"' in code
    assert "Verified on" not in text
    tail = text.split("Real output of that flow", 1)[1]
    for needle in [
        "Added job:",
        "Triggered job:",
        '"status": "success"',
        "HYG-006  scripts/build.sh:1",
        "Removed job:",
    ]:
        assert needle in tail
    assert "NEEDS HUMAN CAPTURE" not in tail.split("```text", 1)[1].split("```", 1)[0]
