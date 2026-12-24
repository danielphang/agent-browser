"""dev-skills/devel-workflow/scripts/unlocked_run_debt.py: code merged since the last unlocked integration run."""
import importlib.util
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "dev-skills" / "devel-workflow" / "scripts" / "unlocked_run_debt.py"
spec = importlib.util.spec_from_file_location("unlocked_run_debt", SCRIPT)
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

LOCKED_RUN = """\
INFO frontmost before launch: pid=633 bundle=com.apple.loginwindow
PASS launch: abx open launches Chrome — exit=0
NOT-EXERCISED launch: frontmost app restored after launch — screen locked (frontmost=loginwindow); front after
NOT-EXERCISED focus: frontmost app restored after new-tab click — screen locked (frontmost=loginwindow); click e8
NOT-EXERCISED focus: frontmost app restored after new-tab click — screen locked (frontmost=loginwindow); click e9
SUMMARY: 1 PASS, 0 FAIL, 3 not exercised, 0 INFO; exit 0
"""
OLD_LOCKED_RUN = """\
INFO frontmost before launch: pid=633 bundle=com.apple.loginwindow
FAIL focus: no focus steal during commands (lsappinfo) — NOT EXERCISED: screen locked (frontmost=loginwindow); s=7
"""
VACUOUS_LOCKED_RUN = """\
INFO frontmost before launch: pid=633 bundle=com.apple.loginwindow
PASS focus: no focus steal during commands (lsappinfo) — samples=7 stolen during=[]
"""
UNLOCKED_RUN = """\
INFO frontmost before launch: pid=69992 bundle=com.mitchellh.ghostty
PASS launch: frontmost app restored after launch — front after launch pid=69992
PASS focus: no focus steal during commands (lsappinfo) — samples=7 stolen during=[]
PASS click: >=10 mousemoves before the click — exit=0
"""
STOPPED_EARLY = """\
INFO frontmost before launch: pid=69992 bundle=com.mitchellh.ghostty
PASS click: >=10 mousemoves before the click — exit=0
"""


def run(text):
    return d.read_run(text.splitlines())


def commit(code=False, *texts, date="2026-12-01T00:00:00+00:00", sha="a" * 40):
    return d.Commit(sha, date, code, [run(t) for t in texts])


def test_locked_run_lists_each_not_exercised_check():
    r = run(LOCKED_RUN)
    assert r.bundle == "com.apple.loginwindow"
    assert r.not_exercised == ["launch: frontmost app restored after launch"] + \
        ["focus: frontmost app restored after new-tab click"] * 2
    assert not d.unlocked(r)


def test_lock_forced_fail_lines_from_before_81_are_not_exercised():
    r = run(OLD_LOCKED_RUN)
    assert r.not_exercised == ["focus: no focus steal during commands (lsappinfo)"]
    assert not d.unlocked(r)


def test_focus_pass_behind_the_login_window_is_not_an_unlocked_run():
    assert not d.unlocked(run(VACUOUS_LOCKED_RUN))


def test_unlocked_run_needs_another_app_in_front_and_a_reported_focus_check():
    assert d.unlocked(run(UNLOCKED_RUN))
    assert run(UNLOCKED_RUN).exercised == 2
    assert not d.unlocked(run(STOPPED_EARLY))


def test_text_without_a_frontmost_line_is_no_run():
    assert run("PASS focus: something — ok\n") is None


def test_debt_counts_code_commits_after_the_newest_unlocked_run():
    commits = [
        commit(True, UNLOCKED_RUN, date="2026-12-01T00:00:00+00:00", sha="1" * 40),
        commit(True, LOCKED_RUN),
        commit(True, UNLOCKED_RUN, date="2026-12-03T10:00:00+00:00", sha="3" * 40),
        commit(True, LOCKED_RUN),
        commit(False),                                               # docs only
        commit(True, LOCKED_RUN, date="2026-12-08T09:00:00+00:00"),  # 4 days 23 h later
    ]
    got = d.debt(commits)
    assert got["last_unlocked"] == {"sha": "33333333", "date": "2026-12-03"}
    assert (got["merges"], got["days"], got["not_exercised"]) == (2, 4, 3)
    assert got["not_exercised_names"] == ["focus: frontmost app restored after new-tab click",
                                          "launch: frontmost app restored after launch"]


def test_debt_is_zero_at_the_commit_that_adds_an_unlocked_run():
    got = d.debt([commit(True, LOCKED_RUN), commit(True, LOCKED_RUN, UNLOCKED_RUN)])
    assert (got["merges"], got["days"]) == (0, 0)
    assert not d.over(got)


def test_with_no_unlocked_run_on_record_every_code_commit_counts():
    got = d.debt([commit(True), commit(True, LOCKED_RUN), commit(False),
                  commit(True, date="2026-12-02T00:00:00+00:00")])
    assert got["last_unlocked"] is None
    assert (got["merges"], got["days"]) == (3, 1)
    assert "no unlocked integration run is on record" in d.line(got, True)


@pytest.mark.parametrize("merges, days, failed", [
    (0, 0, False), (10, 3, False), (11, 0, True), (1, 4, True),
    (0, 400, False),  # nothing merged since the run: time alone is no debt
])
def test_limits(merges, days, failed):
    assert d.over({"merges": merges, "days": days}, max_merges=10, max_days=3) is failed


def test_failing_line_says_what_to_run_and_names_the_issue():
    got = d.debt([commit(True, UNLOCKED_RUN, sha="1" * 40)] + [commit(True, LOCKED_RUN)] * 11)
    text = d.line(got, d.over(got), issue=453)
    assert text.startswith("unlocked-run debt: FAIL - 11 code merges and 0 days since the last unlocked integration "
                           "run (2026-12-01, 11111111); 3 focus checks not exercised")
    assert "stealth-check/t_abx.py` on main" in text and "issue #453" in text
    assert "\n" not in text
    ok = d.line({**got, "merges": 2}, False, issue=453)
    assert ok.startswith("unlocked-run debt: ok - 2 code merges") and "To clear it" not in ok


def test_against_a_git_repo(tmp_path, capsys):
    def git(*args, date="2026-12-01T00:00:00+00:00"):
        env = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date, "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_CONFIG_SYSTEM": "/dev/null", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"}
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       check=True, capture_output=True, env=env)

    def merge(files, date):
        for path, text in files.items():
            (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / path).write_text(text)
        git("add", "-A")
        git("commit", "-m", "merge", date=date)

    git("init", "-b", "main")
    merge({"abx/a.py": "1", "evidence/issues/1-a/r1-coder/integration.txt": UNLOCKED_RUN,
           "evidence/INDEX.md": "not exercised → #158 (one unlocked `t_abx.py` run on main).\n"},
          "2026-12-01T00:00:00+00:00")
    merge({"stealth-check/t_abx.py": "2", "evidence/issues/2-b/r1-coder/integration.txt": LOCKED_RUN},
          "2026-12-02T00:00:00+00:00")
    merge({"README.md": "docs"}, "2026-12-03T00:00:00+00:00")

    assert d.main(["--repo", str(tmp_path)]) == 0
    assert capsys.readouterr().out.startswith("unlocked-run debt: ok - 1 code merges and 2 days since the last "
                                              "unlocked integration run (2026-12-01, ")
    assert d.main(["--repo", str(tmp_path), "--max-merges", "0"]) == 1
    out = capsys.readouterr().out
    assert "FAIL - 1 code merges" in out and "3 focus checks not exercised" in out and "issue #158" in out
    assert d.main(["--repo", str(tmp_path), "--rev", "HEAD~2"]) == 0  # as of the unlocked run's own commit
    assert "ok - 0 code merges and 0 days" in capsys.readouterr().out
    assert d.main(["--repo", str(tmp_path), "--rev", "no-such-rev"]) == 2
    assert capsys.readouterr().out.startswith("unlocked-run debt: error - ")
