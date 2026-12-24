"""dev-skills/devel-workflow/scripts/flake_budget.py: a known flake excused in 3 merged changes fails the check
until its fix is recorded in flakes.tsv."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "dev-skills" / "devel-workflow" / "scripts" / "flake_budget.py"

spec = importlib.util.spec_from_file_location("flake_budget_under_test", SCRIPT)
fb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fb)

FLAKES = {7: (None, "wait: popup"), 9: (12, "type: key window")}


def test_registry_rows_and_comments():
    text = "# issue, fixing PR, check\n\n7\t-\twait: popup\n9\t12\ttype: key window\n"
    assert fb.parse_registry(text) == FLAKES


@pytest.mark.parametrize("line", ["7 - wait: popup", "x\t-\twait", "7\tsoon\twait", "7\t-\t", "7\t-"])
def test_registry_refuses_a_malformed_row(line):
    with pytest.raises(ValueError, match="line 1"):
        fb.parse_registry(line + "\n")


def test_the_repo_registry_parses():
    assert fb.parse_registry(fb.REGISTRY.read_text())


def test_report_line_needs_fail_flake_and_a_registered_issue():
    report = "evidence/issues/20-a/REPORT.md"
    lines = [
        (report, "| run 1: 10 PASS, 1 FAIL, the known flake #7 | pass |"),
        ("evidence/issues/21-b/REPORT.md", "The #7 flake did not show in this run."),         # no fail
        ("evidence/issues/22-c/REPORT.md", "Check for #7 FAILs on main and the branch."),     # no flake word
        ("evidence/issues/23-d/REPORT.md", "1 FAIL, a flake in the #34 check, issue #77."),   # no registered issue
    ]
    assert fb.excuses_in(lines, FLAKES) == {7: {report}}


def test_flakes_txt_line_needs_only_the_issue():
    path = "evidence/issues/20-a/r1-coder/flakes.txt"
    assert fb.excuses_in([(path, "tracked in #7 and #9; #34 is the check")], FLAKES) == {7: {path}, 9: {path}}


def test_one_folder_is_one_change_with_its_earliest_date():
    excuses = {7: {"evidence/issues/20-a/REPORT.md", "evidence/issues/20-a/r1-coder/flakes.txt",
                   "evidence/issues/21-b/REPORT.md"}}
    added = {"evidence/issues/20-a/REPORT.md": "2026-01-03", "evidence/issues/20-a/r1-coder/flakes.txt": "2026-01-02",
             "evidence/issues/21-b/REPORT.md": "2026-01-05"}
    assert fb.tally(excuses, added) == {7: {"20-a": "2026-01-02", "21-b": "2026-01-05"}}


def test_under_budget_is_quiet_and_at_budget_is_named():
    two = {7: {"20-a": "2026-01-02", "21-b": "2026-01-05"}}
    lines, over = fb.report(FLAKES, two, 3, "2026-01-06")
    assert over == [] and not any("OVER BUDGET" in line for line in lines)

    three = {7: {**two[7], "22-c": "2026-01-06"}}
    lines, over = fb.report(FLAKES, three, 3, "2026-01-09")
    assert over == [7]
    assert lines[0] == ("OVER BUDGET  wait: popup (#7): excused in 3 merged changes, first 2026-01-02, "
                        "latest 2026-01-06, 7 days old; fix before the next merge that would excuse it")


def test_a_fixed_flake_is_never_over_budget():
    many = {9: {f"{n}-x": "2026-01-02" for n in range(20, 30)}}
    lines, over = fb.report(FLAKES, many, 3, "2026-01-09")
    assert over == []
    assert lines[-1] == "fixed, not counted: #9 (PR #12)"


def _git(repo, *args, day="2026-01-01"):
    stamp = f"{day}T12:00:00+0000"
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                   cwd=repo, check=True, capture_output=True,
                   env={"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp, "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
                        "HOME": str(repo), "GIT_CONFIG_NOSYSTEM": "1"})


def _merge(repo, folder, day, text="| 9 PASS, 1 FAIL, known flake #7 | pass |\n", name="REPORT.md"):
    path = repo / "evidence" / "issues" / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    _git(repo, "add", "-A", day=day)
    _git(repo, "commit", "-q", "-m", f"change {folder}", day=day)


def test_main_reads_a_rev_of_a_real_repo(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _merge(repo, "20-a", "2026-01-02")
    _merge(repo, "21-b", "2026-01-03", text="tracked in #7\n", name="r1-coder/flakes.txt")
    _merge(repo, "22-c", "2026-01-04", text="No flake seen; #7 stayed quiet.\n")
    registry = tmp_path / "flakes.tsv"
    registry.write_text("7\t-\twait: popup\n")
    monkeypatch.chdir(repo)
    args = ["--rev", "main", "--registry", str(registry)]

    assert fb.main(args) == 0
    assert "#7  excused in 2 merged changes, first 2026-01-02, latest 2026-01-03, 2 days old" in capsys.readouterr().out

    _merge(repo, "23-d", "2026-01-08")
    assert fb.main(args) == 1
    assert "OVER BUDGET  wait: popup (#7): excused in 3 merged changes" in capsys.readouterr().out
    assert fb.main(["--rev", "main~1", "--registry", str(registry)]) == 0   # the commit before is under budget

    registry.write_text("7\t31\twait: popup\n")                              # the fixing PR records itself
    assert fb.main(args) == 0
    assert "fixed, not counted: #7 (PR #31)" in capsys.readouterr().out


def test_main_exits_2_on_a_missing_rev_or_registry(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(ROOT)
    assert fb.main(["--rev", "no-such-rev"]) == 2
    assert fb.main(["--registry", str(tmp_path / "none.tsv")]) == 2
    assert capsys.readouterr().err.count("flake_budget:") == 2
