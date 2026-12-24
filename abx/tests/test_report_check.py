"""`report.py --check` compares an issue's REPORT.md with its evidence folder: every round folder is named, and the
highest unit and integration counts in the raw outputs are stated. Replay on past findings:
evidence/retro-2026-12-24/report-claims/."""
import subprocess
import sys
from pathlib import Path

REPORT_PY = Path(__file__).resolve().parents[2] / "dev-skills" / "devel-workflow" / "scripts" / "report.py"


def folder(tmp_path, report, files):
    root = tmp_path / "7-example"
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    if report is not None:
        (root / "REPORT.md").write_text(report)
    return root


def run_check(root):
    done = subprocess.run([sys.executable, str(REPORT_PY), "--check", str(root)], capture_output=True, text=True)
    return done.returncode, done.stdout.splitlines()


ROUND_1 = {"r1-coder/verdict.json": "{}", "r1-coder/unit.txt": "117 passed in 4.20s\n",
           "r1-coder/integration.txt": "SUMMARY: 219 PASS, 1 FAIL, 5 not exercised, 700 INFO; exit 1\n"}
REPORT_1 = "Unit suite: 117 passed (`r1-coder/unit.txt`). Integration: 219 PASS, 1 FAIL.\n"


def test_a_report_that_matches_its_folder_passes_in_silence(tmp_path):
    assert run_check(folder(tmp_path, REPORT_1, ROUND_1)) == (0, [])


def test_a_round_folder_the_report_never_names_is_one_line(tmp_path):
    later = {"r1-verifier/verdict.json": "{}", "r1-review/verdict.json": "{}", "r1-review2/verdict.json": "{}"}
    report = REPORT_1 + "The second review (`r1-review2/verdict.json`) passed.\n"
    code, lines = run_check(folder(tmp_path, report, ROUND_1 | later))
    assert code == 1
    assert lines == ["7-example: REPORT.md never names round folder r1-review/",
                     "7-example: REPORT.md never names round folder r1-verifier/"]


def test_a_folder_without_a_verdict_is_not_a_round(tmp_path):
    assert run_check(folder(tmp_path, REPORT_1, ROUND_1 | {"gatekeeper/gates.txt": "pass\n"})) == (0, [])


def test_a_unit_count_older_than_the_latest_run_is_one_line(tmp_path):
    rerun = {"r1-coder/rebased-tests.txt": "........\n120 passed in 4.31s\n"}
    code, lines = run_check(folder(tmp_path, REPORT_1, ROUND_1 | rerun))
    assert code == 1
    assert lines == ["7-example: REPORT.md states 117 passed but never 120, the highest unit count in the folder "
                     "(r1-coder/rebased-tests.txt)"]


def test_an_integration_count_older_than_the_latest_run_is_one_line(tmp_path):
    rerun = {"r1-coder/integration-2.txt": "SUMMARY: 220 PASS, 0 FAIL, 5 not exercised, 700 INFO; exit 0\n"}
    code, lines = run_check(folder(tmp_path, REPORT_1, ROUND_1 | rerun))
    assert code == 1
    assert lines == ["7-example: REPORT.md states 219 PASS but never 220, the highest integration count in the folder "
                     "(r1-coder/integration-2.txt)"]


def test_runs_with_fewer_passes_and_counts_with_a_comma_do_not_flag(tmp_path):
    files = {"r1-coder/verdict.json": "{}", "r1-coder/unit.txt": "1192 passed in 58.10s\n",
             "r1-coder/red-on-main.txt": "2 failed, 1190 passed in 57.00s\n", "r1-coder/new-test.txt": "1 passed in 0.10s\n"}
    assert run_check(folder(tmp_path, "`r1-coder/unit.txt`: 1,192 passed.\n", files)) == (0, [])


def test_a_report_that_states_no_count_gets_no_count_line(tmp_path):
    assert run_check(folder(tmp_path, "Docs only (`r1-coder/diff.txt`).\n", ROUND_1)) == (0, [])


def test_a_missing_report_is_one_line(tmp_path):
    assert run_check(folder(tmp_path, None, ROUND_1)) == (1, ["7-example: no REPORT.md"])
